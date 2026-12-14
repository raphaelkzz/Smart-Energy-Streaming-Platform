FROM smart-energy-flink:1.20.5 AS flinklibs
FROM eclipse-temurin:17-jdk AS build
COPY --from=flinklibs /opt/flink/lib /flinklib
COPY ResearchJob.java /src/ResearchJob.java
RUN mkdir -p /classes && javac -cp '/flinklib/*' -d /classes /src/ResearchJob.java && jar --create --file /research-job.jar -C /classes .
FROM smart-energy-flink:1.20.5
COPY --from=build /research-job.jar /opt/flink/usrlib/research-job.jar
