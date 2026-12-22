# May this caller do this? Every one of our servers asks here, once per request.
#
# The question (input):  subject: who is calling    tool: the tool's name, or ""    places: what it would open
# The tables (data):     groups, tools, labels, from data.json next to this file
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
}

# Where the caller is. "inside" means: the front door has already checked it.
region_known if input.subject.region in {"eu", "us", "other", "inside"}

# Most things may travel. A label with a region stays there.
region_fits(label) if not label.region

region_fits(label) if input.subject.region in {label.region, "inside"}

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
	reason := sprintf("this has to stay in the region %s, and you are calling from %s", [label.region, input.subject.region])
}

why_closed(place) := "this belongs to the other side of the deal" if {
	region_fits(data.labels[place])
	input.subject.side != "advisor"
}

why_closed(place) := sprintf("this is for the clean team; it needs a purpose, one of: %s", [wanted]) if {
	region_fits(data.labels[place])
	input.subject.side == "advisor"
	wanted := concat(", ", data.labels[place].purposes)
}
