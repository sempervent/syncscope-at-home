group "default" {
  targets = ["mock-ntp"]
}

target "mock-ntp" {
  context    = "./demo/mock-ntp"
  dockerfile = "Dockerfile"
  tags       = ["syncscope-mock-ntp:local"]
  platforms  = ["linux/amd64", "linux/arm64"]
}
