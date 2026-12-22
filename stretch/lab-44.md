# Lab 44 stretch: the clean team rests at weekends

In `policies/access.rego`, a new fact:

```rego
weekend if time.weekday(time.parse_rfc3339_ns(input.subject.at)) in {"Saturday", "Sunday"}
```

The rule for the clean team gets one more line:

```rego
may_open(label) if {
	label.sensitivity == "clean-team"
	input.subject.side == "advisor"
	input.subject.purpose in label.purposes
	not weekend
}
```

And people should hear the real reason, so the last sentence is split in two:

```rego
why_closed(place) := "the clean team rests at weekends" if {
	input.subject.side == "advisor"
	input.subject.purpose in data.labels[place].purposes
	weekend
}

why_closed(place) := sprintf("this is for the clean team; it needs a purpose, one of: %s", [wanted]) if {
	input.subject.side == "advisor"
	not input.subject.purpose in data.labels[place].purposes
	wanted := concat(", ", data.labels[place].purposes)
}
```

In `policies/access_test.rego`, we choose the day ourselves:

```rego
test_the_clean_team_rests_at_weekends if {
	some case in data.cases
	case.note == "a recall check opens the contract"
	on_friday := json.patch(case.input, [{"op": "add", "path": "/subject/at", "value": "2027-01-08T12:00:00Z"}])
	on_saturday := json.patch(case.input, [{"op": "add", "path": "/subject/at", "value": "2027-01-09T12:00:00Z"}])
	access.allow with input as on_friday
	not access.allow with input as on_saturday
}
```

The time comes from the question, never from a clock inside the rule. So the test runs on a Tuesday, too. And the hours are
UTC: a weekend starts at a different moment in Boston than in Lübeck. Ask your lawyer which one counts!
