FROM flink:1.20.5-scala_2.12-java17

ARG KAFKA_CONNECTOR_VERSION=3.4.0-1.20
ARG KAFKA_CONNECTOR_URL=https://repo1.maven.org/maven2/org/apache/flink/flink-sql-connector-kafka/${KAFKA_CONNECTOR_VERSION}/flink-sql-connector-kafka-${KAFKA_CONNECTOR_VERSION}.jar

RUN curl --fail --silent --show-error --location \
    "${KAFKA_CONNECTOR_URL}" \
    --output /opt/flink/lib/flink-sql-connector-kafka-${KAFKA_CONNECTOR_VERSION}.jar
