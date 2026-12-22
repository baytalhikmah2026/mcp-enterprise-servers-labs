package larkspur.access_test

import data.larkspur.access

# Every story from cases_test.json is a test of its own. The Python tests read the same file.
test_cases[case.note] if {
	some case in data.cases
	access.allow == case.allow with input as case.input with data.paused as ""
}

about_people := [case | some case in data.cases; case.people]

test_people[case.note] if {
	some case in about_people
	access.people == case.people with input as case.input with data.paused as ""
}

test_no_question_no_yes if not access.allow with input as {}

test_a_missing_fact_is_a_no if {
	some case in data.cases
	case.note == "a recall check opens the contract"
	every fact in ["roles", "side", "purpose", "region"] {
		not access.allow with input as json.remove(case.input, [concat("/", ["subject", fact])])
	}
}

test_a_no_has_a_reason if {
	every case in data.cases {
		(count(access.reasons) == 0) == case.allow with input as case.input with data.paused as ""
	}
}

test_paused_means_no if {
	every case in data.cases {
		not access.allow with input as case.input with data.paused as "a test"
	}
}
