variable "region" {
  description = "Which data centre this cluster plays: eu or us"
  type        = string
  default     = "eu"

  validation {
    condition     = contains(["eu", "us"], var.region)
    error_message = "We only have two regions: eu and us."
  }
}

variable "project" {
  description = "The project folder on this computer"
  type        = string
}
