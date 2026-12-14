import java.nio.charset.StandardCharsets;
import java.math.BigDecimal;
import java.util.*;
import org.apache.flink.api.common.eventtime.WatermarkStrategy;
import org.apache.flink.api.common.serialization.SimpleStringSchema;
import org.apache.flink.api.common.state.*;
import org.apache.flink.api.common.typeinfo.TypeInformation;
import org.apache.flink.configuration.Configuration;
import org.apache.flink.connector.base.DeliveryGuarantee;
import org.apache.flink.connector.kafka.source.KafkaSource;
import org.apache.flink.connector.kafka.source.enumerator.initializer.OffsetsInitializer;
import org.apache.flink.connector.kafka.source.reader.deserializer.KafkaRecordDeserializationSchema;
import org.apache.flink.connector.kafka.sink.*;
import org.apache.flink.streaming.api.environment.StreamExecutionEnvironment;
import org.apache.flink.streaming.api.functions.KeyedProcessFunction;
import org.apache.flink.util.Collector;
import org.apache.flink.kafka.shaded.org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.flink.shaded.jackson2.com.fasterxml.jackson.databind.*;
import org.apache.flink.shaded.jackson2.com.fasterxml.jackson.databind.node.ObjectNode;

/** Single-partition research contract. State and input offsets are checkpointed.
 * The per-run frontier follows accepted delivery order (not periodic wall-clock timers).
 * Kafka sink is at-least-once; ClickHouse exposes logical rows by stable keys.
 */
public class ResearchJob {
    static final ObjectMapper JSON = new ObjectMapper();
    static final long STEP = 900000L, LAG = 300000L;
    public static class Wire implements java.io.Serializable {
        public String run, payload;
        public long offset;
        public Wire() {}
        public Wire(String r, String p, long o) { run=r; payload=p; offset=o; }
    }
    public static class Decode implements KafkaRecordDeserializationSchema<Wire> {
        public void deserialize(ConsumerRecord<byte[],byte[]> r, Collector<Wire> out) {
            out.collect(new Wire(r.key()==null?"unkeyed":new String(r.key(),StandardCharsets.UTF_8),
                r.value()==null?"null":new String(r.value(),StandardCharsets.UTF_8),r.offset()));
        }
        public TypeInformation<Wire> getProducedType() { return TypeInformation.of(Wire.class); }
    }
    static boolean text(JsonNode e,String key) { return e.hasNonNull(key)&&e.get(key).isTextual()&&!e.get(key).asText().isBlank(); }
    static String invalid(JsonNode e) {
        try {
            if (!e.isObject() || !e.path("schema_version").isIntegralNumber() || e.path("schema_version").asInt()!=2) return "invalid";
            if (!text(e,"event_id") || !text(e,"meter_id") || !text(e,"power_kw")) return "invalid";
            BigDecimal p=new BigDecimal(e.get("power_kw").asText());
            if (p.signum()<0 || !Double.isFinite(p.doubleValue())) return "invalid";
            if (!e.path("event_time_ms").isIntegralNumber() || !e.path("interval_end_ms").isIntegralNumber()) return "invalid";
            long t=e.get("event_time_ms").asLong();
            if(t<0||t%STEP!=0||e.get("interval_end_ms").asLong()!=t+STEP) return "invalid";
            String kind=e.path("record_kind").asText();
            if(kind.equals("tail")) return null;
            if(!kind.equals("measurement")||!text(e,"dataset_id")||!text(e,"source_local_time")||!e.path("time_basis").asText().equals("simulated_regular_15m")) return "invalid";
            if(!Arrays.asList("train","validation","test").contains(e.path("split").asText())) return "invalid";
            String q=e.path("source_day_quality").asText();
            if(!Arrays.asList("regular","dst_transition_day").contains(q)||!e.path("consumption_evaluation_eligible").isBoolean()||e.get("consumption_evaluation_eligible").asBoolean()!=q.equals("regular")) return "invalid";
            return null;
        } catch(Exception ex) { return "invalid"; }
    }
    public static class Contract extends KeyedProcessFunction<String,Wire,String> {
        private transient MapState<String,String> seen, pending;
        private transient ValueState<Long> frontier;
        @Override public void open(Configuration c) {
            seen=getRuntimeContext().getMapState(new MapStateDescriptor<>("first-events",String.class,String.class));
            pending=getRuntimeContext().getMapState(new MapStateDescriptor<>("open-windows",String.class,String.class));
            frontier=getRuntimeContext().getState(new ValueStateDescriptor<>("frontier",Long.class));
        }
        ObjectNode row(Wire w,String kind,String id) {
            ObjectNode o=JSON.createObjectNode();
            o.put("run_id",w.run);o.put("kind",kind);o.put("item_id",id);o.put("source_offset",w.offset);
            return o;
        }
        @Override public void processElement(Wire w,Context ctx,Collector<String> out) throws Exception {
            long wm=frontier.value()==null?-1:frontier.value();
            JsonNode envelope=null,e=null; String reason=null;
            try { envelope=JSON.readTree(w.payload); e=envelope.get("event"); if(e==null) reason="invalid"; }
            catch(Exception ex) { reason="parse_error"; }
            if(reason==null) reason=invalid(e);
            if(reason==null && (!w.run.equals(envelope.path("run_id").asText()) || !envelope.path("produced_at_ms").isIntegralNumber())) reason="invalid";
            if(reason==null) {
                String id=e.get("event_id").asText();
                if(e.get("record_kind").asText().equals("tail")) reason="tail";
                else if(seen.contains(id)) reason=JSON.readTree(seen.get(id)).equals(e)?"duplicate":"conflict";
                else if(e.get("interval_end_ms").asLong()<=wm) reason="late";
                else {
                    reason="accepted"; seen.put(id,e.toString());
                    pending.put(e.get("meter_id").asText()+":"+e.get("event_time_ms").asLong(),envelope.toString());
                }
                if(reason.equals("accepted")||reason.equals("tail")) {
                    wm=Math.max(wm,e.get("event_time_ms").asLong()-LAG);frontier.update(wm);
                    List<String> closed=new ArrayList<>();
                    for(Map.Entry<String,String> p:pending.entries()) {
                        JsonNode env=JSON.readTree(p.getValue()), v=env.get("event");
                        if(v.get("interval_end_ms").asLong()>wm) continue;
                        ObjectNode o=row(w,"window",p.getKey());
                        o.put("meter_id",v.get("meter_id").asText());o.put("window_start_ms",v.get("event_time_ms").asLong());o.put("window_end_ms",v.get("interval_end_ms").asLong());
                        o.put("power_kw",v.get("power_kw").asText());o.put("energy_kwh",new BigDecimal(v.get("power_kw").asText()).divide(new BigDecimal(4)).toPlainString());o.put("reading_count",1);
                        o.put("produced_at_ms",env.get("produced_at_ms").asLong());o.put("watermark_ms",wm);
                        out.collect(o.toString());closed.add(p.getKey());
                    }
                    for(String key:closed) pending.remove(key);
                }
            }
            ObjectNode audit=row(w,"audit",Long.toString(w.offset));audit.put("reason",reason);audit.put("watermark_ms",wm);
            audit.put("delivery_seq",envelope==null?-1:envelope.path("delivery_seq").asLong(-1));
            out.collect(audit.toString());
        }
    }
    public static void main(String[] args) throws Exception {
        StreamExecutionEnvironment env=StreamExecutionEnvironment.getExecutionEnvironment();
        env.setParallelism(1);env.enableCheckpointing(5000);
        KafkaSource<Wire> source=KafkaSource.<Wire>builder().setBootstrapServers("redpanda:9092")
            .setTopics("energy.research.raw").setGroupId("research-flink")
            .setStartingOffsets(OffsetsInitializer.earliest()).setDeserializer(new Decode()).build();
        KafkaSink<String> sink=KafkaSink.<String>builder().setBootstrapServers("redpanda:9092")
            .setRecordSerializer(KafkaRecordSerializationSchema.builder().setTopic("energy.research.flink").setValueSerializationSchema(new SimpleStringSchema()).build())
            .setDeliveryGuarantee(DeliveryGuarantee.AT_LEAST_ONCE).build();
        env.fromSource(source,WatermarkStrategy.noWatermarks(),"raw-bytes").uid("research-source")
            .keyBy(w->w.run).process(new Contract()).uid("research-contract").name("delivery-order-contract")
            .sinkTo(sink).uid("research-sink");
        env.execute("UCI research contract v2");
    }
}
