FROM maven:3.9-eclipse-temurin-21@sha256:c07f7ccfb8ca6c9fa29ee523f00afa7d2ca6132c92f8652c4aebb5ee3491f502 AS build
WORKDIR /app
COPY pom.xml ./
COPY src ./src
RUN mvn -B package
FROM maven:3.9-eclipse-temurin-21@sha256:c07f7ccfb8ca6c9fa29ee523f00afa7d2ca6132c92f8652c4aebb5ee3491f502
WORKDIR /app
COPY --from=build /app/target/starter-0.1.0.jar ./starter.jar
USER 10001
# Library starter: supply the application entrypoint before deployment.
CMD ["java", "-version"]
