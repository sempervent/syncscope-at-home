group "default" {
  targets = ["demo-db", "mock-ntp", "ntp-ingest"]
}

target "demo-db" {
  context    = "./demo/db"
  dockerfile = "Dockerfile"
  tags       = ["syncscope-demo-db:local"]
  platforms  = ["linux/amd64", "linux/arm64"]
}

target "mock-ntp" {
  context    = "./demo/mock-ntp"
  dockerfile = "Dockerfile"
  tags       = ["syncscope-mock-ntp:local"]
  platforms  = ["linux/amd64", "linux/arm64"]
}

target "ntp-ingest" {
  context    = "."
  dockerfile = "demo/ntp-ingest/Dockerfile"
  tags       = ["syncscope-ntp-ingest:local"]
  platforms  = ["linux/amd64", "linux/arm64"]
}
