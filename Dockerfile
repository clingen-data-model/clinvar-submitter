# For more information on these images, and use of Clojure in Docker
# https://hub.docker.com/_/clojure
FROM clojure:temurin-11-lein AS builder

# Copying and building deps as a separate step in order to mitigate
# the need to download new dependencies every build.
COPY project.clj /usr/src/app/project.clj
WORKDIR /usr/src/app
RUN lein deps 


COPY . /usr/src/app
RUN lein uberjar

# Using image without lein for deployment.
FROM eclipse-temurin:11-jre
LABEL maintainer="Clingen Developers <clingendevs@broadinstitute.org>"

COPY --from=builder /usr/src/app/target/uberjar/app.jar /app/app.jar

EXPOSE 3000

CMD ["java", "-jar", "/app/app.jar"]
