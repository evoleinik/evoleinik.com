# {{ .Site.Title }}

{{ partial "home_intro_text.html" . }}
{{- $posts := where .Site.RegularPages "Section" "posts" }}
{{ range $topic := .Site.Params.topics }}{{ with where $posts "Params.topic" $topic.key }}
## {{ $topic.name }}
{{ range .ByDate.Reverse }}
- [{{ .Title }}]({{ .Permalink }}) - {{ .Date.Format "2006-01-02" }}
{{- end }}
{{ end }}{{ end -}}
