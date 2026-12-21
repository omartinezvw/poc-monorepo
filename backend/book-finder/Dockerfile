FROM eclipse-temurin:21.0.9_10-jre
COPY --chmod=644 build/libs/book-finder.jar /app.jar
USER 10001
ENTRYPOINT ["java", "-jar", "/app.jar"]
