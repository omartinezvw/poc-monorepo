FROM eclipse-temurin:21.0.9_10-jre
COPY --chmod=644 build/libs/insights.jar /app.jar
USER 10001
ENTRYPOINT ["java", "-jar", "/app.jar"]
