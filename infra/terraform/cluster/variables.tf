variable "region" {
  description = "Which data centre this cluster plays: eu or us"
  type        = string

  validation {
    condition     = contains(["eu", "us"], var.region)
    error_message = "We only have two regions: eu and us."
  }
}

variable "project" {
  description = "The project folder on this computer"
  type        = string
}

variable "doors" {
  description = "Which port of the cluster is which port on this computer"
  type        = map(number)
}

variable "folders" {
  description = "The folders of the project that this site may see. Everything else isn't there"
  type        = list(string)
}
