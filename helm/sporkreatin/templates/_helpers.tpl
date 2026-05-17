{{- define "sporkreatin.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "sporkreatin.fullname" -}}
{{- printf "%s-%s" .Release.Name (include "sporkreatin.name" .) | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "sporkreatin.labels" -}}
app.kubernetes.io/name: {{ include "sporkreatin.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" }}
{{- end -}}
