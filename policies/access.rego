# May this caller do this? Every one of our servers asks here, once per request.
#
# The question (input):  subject: who is calling    tool: the tool's name, or ""    places: what it would open
#                        environment.home: the region where the server stands that is asking us
#                        environment.attestation: the pass of the program that is calling, if it has shown one
# The tables (data):     groups, tools, labels, from data.json; the verifier's public key, from attestation.json
package larkspur.access

default allow := false

allow if {
	data.paused == "" # somebody can stop everything: scripts/policy.sh pause "why"
	region_known
	count(roles) > 0
	purpose_fits
	tool_fits
	every place in input.places { place in readable }
}

# The jobs that mean something here. Keycloak has a few of its own, and they open nothing.
roles contains role if {
	some role in input.subject.roles
	role in data.groups.everyone
}

# The tools that come with these jobs. A tool that isn't in the table is for nobody.
tools contains tool if {
	some tool, group in data.tools
	some role in roles
	role in data.groups[group]
}

tool_fits if input.tool == ""

tool_fits if input.tool in tools

# A purpose must be one that somebody has agreed to.
purpose_fits if input.subject.purpose == ""

purpose_fits if input.subject.purpose in input.subject.cleared_for

# The places that this caller may open.
readable contains place if {
	count(roles) > 0
	purpose_fits
	some place, label in data.labels
	may_open(label)
	region_fits(label)
	seal_fits(label)
}

# Where the caller is. "inside" means: the front door has already checked it.
region_known if input.subject.region in {"eu", "us", "other", "inside"}

# Most things may travel. A label with a region stays there: the server must stand there, and so must the caller.
region_fits(label) if not label.region

region_fits(label) if {
	input.environment.home == label.region
	input.subject.region in {label.region, "inside"}
}

# Most things need no seal. A sealed one opens only for a program that has shown what it is.
seal_fits(label) if not label.sealed

seal_fits(_) if attested

attested if {
	[genuine, _, claims] := io.jwt.decode_verify(input.environment.attestation, {
		"cert": data.attestation.key,
		"alg": "ES256",
		"iss": "larkspur-verifier",
		"aud": "larkspur-sealed-documents",
	})
	genuine
	claims.sub == input.subject.client_id # a borrowed pass doesn't count
}

may_open(label) if label.sensitivity == "open"

may_open(label) if label.side == input.subject.side

may_open(label) if {
	label.sensitivity in {"internal", "personal"}
	input.subject.side == "advisor"
}

may_open(label) if {
	label.sensitivity == "clean-team"
	input.subject.side == "advisor"
	input.subject.purpose in label.purposes
}

# How personal data leaves the building: as it is, half covered, or not at all.
people := "show" if {
	input.subject.side in {"quillon", "halvenwick"} # they only see their own people anyway
} else := "show" if {
	"advisor-lead" in roles
	input.subject.purpose == "recall-check"
} else := "mask" if {
	"clean-team" in roles
	input.subject.purpose == "recall-check"
} else := "hide"

# Why not? For people. The decision above never looks at these sentences.
reasons contains sprintf("the assistant is stopped: %s", [data.paused]) if data.paused != ""

reasons contains "we can't tell where you are calling from" if not region_known

reasons contains "nobody has given you a role here" if count(roles) == 0

reasons contains "your role doesn't include this tool" if {
	count(roles) > 0
	not tool_fits
}

reasons contains sprintf("you aren't cleared for the purpose '%s'", [input.subject.purpose]) if not purpose_fits

reasons contains why_closed(place) if {
	count(roles) > 0
	purpose_fits
	some place in input.places
	not place in readable
}

why_closed(place) := "this address isn't on our map" if not data.labels[place]

why_closed(place) := reason if {
	label := data.labels[place]
	not region_fits(label)
	input.environment.home == label.region
	reason := sprintf("this has to stay in the region %s, and you are calling from %s", [label.region, input.subject.region])
}

why_closed(place) := reason if {
	label := data.labels[place]
	label.region
	not input.environment.home == label.region
	reason := sprintf("this has to stay in the region %s, and this server doesn't stand there", [label.region])
}

why_closed(place) := "this is sealed: it only opens for a program with a fresh pass of its own" if {
	region_fits(data.labels[place])
	not seal_fits(data.labels[place])
}

why_closed(place) := "this belongs to the other side of the deal" if {
	region_fits(data.labels[place])
	seal_fits(data.labels[place])
	input.subject.side != "advisor"
}

why_closed(place) := sprintf("this is for the clean team; it needs a purpose, one of: %s", [wanted]) if {
	region_fits(data.labels[place])
	seal_fits(data.labels[place])
	input.subject.side == "advisor"
	wanted := concat(", ", data.labels[place].purposes)
}
