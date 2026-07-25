variable "project_id" {
  description = "Google Cloud project used for the optional reference deployment."
  type        = string
}

variable "region" {
  description = "Region with Confidential VM support."
  type        = string
  default     = "us-central1"
}

variable "zone" {
  description = "Zone with Confidential VM support."
  type        = string
  default     = "us-central1-a"
}

variable "instance_name" {
  description = "Name of the disposable reference VM."
  type        = string
  default     = "codetrials-attestation-reference"
}
