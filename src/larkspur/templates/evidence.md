# Evidence report: {{ report.framework }}

Project Larkspur, written by a program on {{ report.written }}. The logbooks hold {{ report.decisions }} decisions
{%- if report.first_line %}, the first one from {{ report.first_line[:10] }}{% endif %}.
This report shows what we can prove. Whether that is enough is for a person to decide.
{% if report.framework == "EU AI Act" %}
Articles 12, 14 and 26 bind high-risk uses only, from 2 December 2027. None of our uses that are switched on is one.
We follow them anyway, because they are good practice.
{% endif %}

{% for finding in report.findings %}
## {{ loop.index }}. {{ finding.question }}

- **Rule:** {{ finding.article }}
- **Status:** {{ finding.status }}
- **Facts:** {{ finding.facts }}

{% endfor %}
## Signed off by

Name and date: ______________________________
