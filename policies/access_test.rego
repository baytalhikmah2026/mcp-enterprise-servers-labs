package larkspur.access_test

import data.larkspur.access

# Every story from cases_test.json is a test of its own. The Python tests read the same file.
# If a story doesn't say where the server stands, it stands in the EU.
asked(case) := object.union({"environment": {"home": "eu"}}, case.input)

test_cases[case.note] if {
	some case in data.cases
	access.allow == case.allow with input as asked(case) with data.paused as ""
}

about_people := [case | some case in data.cases; case.people]

test_people[case.note] if {
	some case in about_people
	access.people == case.people with input as asked(case) with data.paused as ""
}

test_no_question_no_yes if not access.allow with input as {}

test_a_missing_fact_is_a_no if {
	some case in data.cases
	case.note == "a recall check opens the contract"
	every fact in ["roles", "side", "purpose", "region"] {
		not access.allow with input as json.remove(asked(case), [concat("/", ["subject", fact])])
	}
}

test_a_no_has_a_reason if {
	every case in data.cases {
		(count(access.reasons) == 0) == case.allow with input as asked(case) with data.paused as ""
	}
}

test_an_unknown_home_is_a_no if {
	some case in data.cases
	case.note == "Halvenwick knows its own customers"
	access.allow with input as asked(case) with data.paused as ""
	not access.allow with input as case.input with data.paused as ""
}

test_paused_means_no if {
	every case in data.cases {
		not access.allow with input as asked(case) with data.paused as "a test"
	}
}

# The sealed folder. The seal itself is checked by OPA's own function; here it's played, so the tests need no clock.
sealed_question := {
	"subject": {
		"client_id": "larkspur-sealed-desk", "side": "advisor", "roles": ["clean-team"],
		"purpose": "antitrust-review", "cleared_for": ["antitrust-review"], "region": "inside",
	},
	"tool": "",
	"places": ["s3://deal-files/sealed/"],
	"environment": {"attestation": "a pass"},
}

says_yes(_, _) := [true, {}, {"sub": "larkspur-sealed-desk"}]

says_no(_, _) := [false, {}, {}]

test_sealed_opens_with_a_pass if {
	access.allow with input as sealed_question with data.paused as "" with io.jwt.decode_verify as says_yes
}

test_sealed_stays_closed if {
	without := json.remove(sealed_question, ["/environment"])
	borrowed := json.patch(sealed_question, [{"op": "replace", "path": "/subject/client_id", "value": "larkspur-agent"}])
	not access.allow with input as sealed_question with data.paused as "" with io.jwt.decode_verify as says_no
	not access.allow with input as without with data.paused as "" with io.jwt.decode_verify as says_yes
	not access.allow with input as borrowed with data.paused as "" with io.jwt.decode_verify as says_yes
}
