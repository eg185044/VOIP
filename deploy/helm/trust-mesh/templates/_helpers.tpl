{{- define "trust-mesh.labels" -}}
app.kubernetes.io/part-of: trust-mesh
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end -}}

{{- define "trust-mesh.image" -}}
{{- $registry := .root.Values.image.registry -}}
{{- if $registry -}}
{{ $registry }}/{{ .image }}:{{ .root.Values.image.tag }}
{{- else -}}
{{ .image }}:{{ .root.Values.image.tag }}
{{- end -}}
{{- end -}}
