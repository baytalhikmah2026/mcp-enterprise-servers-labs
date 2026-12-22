// Who supplies what, and where it ends up. Synthetic data for a training course. Running this twice does no harm.
CREATE CONSTRAINT thing_name IF NOT EXISTS FOR (t:Thing) REQUIRE t.name IS UNIQUE;

// The dots of our picture. Every one is a Thing, and also something more precise.
UNWIND [
  ['Corvane Valves', 'Supplier', 'halvenwick'],
  ['Lindholt Springs', 'Supplier', 'halvenwick'],
  ['Tessaly Polymers', 'Supplier', 'shared'],
  ['Brightwater Glass', 'Supplier', 'quillon'],
  ['steel spring', 'Part', 'halvenwick'],
  ['valve housing', 'Part', 'halvenwick'],
  ['pressure valve', 'Part', 'halvenwick'],
  ['soft tube', 'Part', 'halvenwick'],
  ['vial', 'Part', 'quillon'],
  ['rubber stopper', 'Part', 'quillon'],
  ['infusion pump', 'Product', 'halvenwick'],
  ['QB-17', 'Product', 'quillon'],
  ['Bellmere Clinics', 'Customer', 'halvenwick'],
  ['Norrvik Care Homes', 'Customer', 'halvenwick'],
  ['Rueda Hospital Group', 'Customer', 'shared']
] AS row
MERGE (t:Thing {name: row[0]})
SET t.kind = row[1], t.side = row[2], t:$(row[1]);

// The lines between them. Each line belongs to a side, too.
UNWIND [
  ['Lindholt Springs', 'MAKES', 'steel spring', 'halvenwick'],
  ['Tessaly Polymers', 'MAKES', 'valve housing', 'halvenwick'],
  ['Corvane Valves', 'MAKES', 'pressure valve', 'halvenwick'],
  ['Tessaly Polymers', 'MAKES', 'soft tube', 'halvenwick'],
  ['Brightwater Glass', 'MAKES', 'vial', 'quillon'],
  ['Tessaly Polymers', 'MAKES', 'rubber stopper', 'quillon'],
  ['steel spring', 'GOES_INTO', 'pressure valve', 'halvenwick'],
  ['valve housing', 'GOES_INTO', 'pressure valve', 'halvenwick'],
  ['pressure valve', 'GOES_INTO', 'infusion pump', 'halvenwick'],
  ['soft tube', 'GOES_INTO', 'infusion pump', 'halvenwick'],
  ['vial', 'GOES_INTO', 'QB-17', 'quillon'],
  ['rubber stopper', 'GOES_INTO', 'QB-17', 'quillon'],
  ['infusion pump', 'DELIVERED_TO', 'Bellmere Clinics', 'halvenwick'],
  ['infusion pump', 'DELIVERED_TO', 'Norrvik Care Homes', 'halvenwick'],
  ['infusion pump', 'DELIVERED_TO', 'Rueda Hospital Group', 'halvenwick'],
  ['QB-17', 'DELIVERED_TO', 'Rueda Hospital Group', 'quillon']
] AS row
MATCH (a:Thing {name: row[0]}), (b:Thing {name: row[2]})
MERGE (a)-[line:$(row[1])]->(b)
SET line.side = row[3];
