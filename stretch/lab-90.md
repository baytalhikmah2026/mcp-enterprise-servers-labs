# Lab 90, Stretch Challenge: eight trades move to the airport

There's more than one good answer. Here's one page as it could lie on the manager's desk.

## An assistant for the airport

| Trade | Address | What it does | What it can't do |
|---|---|---|---|
| Flights | `flight://{number}/{day}` | says where, when and which gate | move a flight |
| Suitcases | `bags://{airline}/{tag}` | finds a suitcase and says where it was seen last | show one airline the bags of another |
| Cold store | `cold://rooms/{room}/history` | knows the temperature of the last hours, also without a line | change it |
| Runway lights | `lights://runways/{runway}` | reads what's switched on | switch anything |

**Airline A doesn't see the suitcases, passengers and delays of airlines B and C.** The airline stands in the address, so the judge can
decide by the place, just like Quillon and Halvenwick in our deal. Flights are on the big board anyway: open to everybody.

**The cold store gets a small computer of its own.** Medicines can't wait until somebody has repaired a cable. It measures,
writes it down, rings on the spot, and reports to the office when the line is back.

**Not connected for writing: the runway lights.** In hall 2, we allowed one knob, because there's a second brake in the controller and
a wrong degree does no harm for a while. With an aircraft landing, a wrong light does harm in a second. The people in the tower
do this, with their own system. The assistant may read what's on, and tell somebody if it looks strange.

**And who says yes?** For everything that sends a suitcase on its way, a person at the counter. The question shows the tag, the name
of the airline, and the flight it goes on.

## Why is there a "no" on this page?

Because it's the sentence that makes the rest believable. "An AI can do everything here" makes a manager nervous, and rightly so.
"These four things, and this one never" is a plan.
