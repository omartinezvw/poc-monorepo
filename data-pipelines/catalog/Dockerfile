FROM apache/spark:4.0.1-python3
USER root
COPY requirements.txt /tmp/requirements.txt
RUN python3 -m pip install --no-cache-dir --target /opt/catalog -r /tmp/requirements.txt
ADD --chmod=644 https://repo.maven.apache.org/maven2/org/apache/spark/spark-sql-kafka-0-10_2.13/4.0.1/spark-sql-kafka-0-10_2.13-4.0.1.jar /opt/spark/jars/
ADD --chmod=644 https://repo.maven.apache.org/maven2/org/apache/spark/spark-token-provider-kafka-0-10_2.13/4.0.1/spark-token-provider-kafka-0-10_2.13-4.0.1.jar /opt/spark/jars/
ADD --chmod=644 https://repo.maven.apache.org/maven2/org/apache/kafka/kafka-clients/3.9.1/kafka-clients-3.9.1.jar /opt/spark/jars/
ADD --chmod=644 https://repo.maven.apache.org/maven2/org/apache/commons/commons-pool2/2.12.0/commons-pool2-2.12.0.jar /opt/spark/jars/
USER 185
