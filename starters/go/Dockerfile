FROM golang:1@sha256:69a66737734b5ce5a8fd0d5f4a6f2cfa052d4c5771d9617947b0603680551deb AS build
WORKDIR /app
COPY go.mod ./
COPY src ./src
COPY cmd ./cmd
RUN CGO_ENABLED=0 go build -trimpath -o /app/starter ./cmd/app
FROM gcr.io/distroless/static-debian12:nonroot@sha256:26f9b99f2463f55f20db19feb4d96eb88b056e0f1be7016bb9296a464a89d772
COPY --from=build /app/starter /starter
USER 65532:65532
ENTRYPOINT ["/starter"]
