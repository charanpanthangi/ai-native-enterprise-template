FROM golang:1.23-bookworm@sha256:60deed95d3888cc5e4d9ff8a10c54e5edc008c6ae3fba6187be6fb592e19e8c0 AS build
WORKDIR /app
COPY go.mod ./
COPY src ./src
COPY cmd ./cmd
RUN CGO_ENABLED=0 go build -trimpath -o /app/starter ./cmd/app
FROM gcr.io/distroless/static-debian12:nonroot@sha256:26f9b99f2463f55f20db19feb4d96eb88b056e0f1be7016bb9296a464a89d772
COPY --from=build /app/starter /starter
ENTRYPOINT ["/starter"]
