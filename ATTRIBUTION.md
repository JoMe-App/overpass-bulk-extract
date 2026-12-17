# Licensing and attribution

This is a plain-language summary, not legal advice. If you plan to redistribute
extracts commercially, check with the OpenStreetMap Foundation's licensing
group or a lawyer.

## Two different things, two licences

| What | Licence |
| --- | --- |
| The code in this repository | Apache-2.0 ([LICENSE](LICENSE)) |
| Data you extract with it | ODbL 1.0, © OpenStreetMap contributors |

The ODbL applies to the data, not to the code that fetched it. Using this tool
does not make your own software ODbL.

## When you publish extracted data

The files this tool writes are unmodified OSM elements, which makes them an
extract of the OSM database. If you publish or redistribute them:

- keep the `attribution` field, and credit "© OpenStreetMap contributors";
- make clear the data is under the ODbL and link to
  <https://www.openstreetmap.org/copyright>;
- if you combine them with other data into a new database and publish that, the
  share-alike condition can apply to the result.

Keeping extracts private, or using them as an internal input, carries no
publication duties.

## Derived outputs

If you build maps, scores or other works from an extract, the OSM Foundation's
[Produced Work guideline](https://osmfoundation.org/wiki/Licence/Community_Guidelines/Produced_Work_-_Guideline)
says that a published result intended for extracting the original data is a
database, otherwise it is a Produced Work. Produced Works need attribution, and
the underlying database must be available, which for OSM data is the case.

## Overpass instances

Public Overpass servers have their own usage policies. Set a real contact in
`--user-agent`, keep the request delay on, and use your own server for bulk runs.
The Overpass software and the Docker image used in
[docs/local-overpass.md](docs/local-overpass.md) are separate projects with
their own licences, and are not part of this repository. Geofabrik extracts are
OSM data and carry the same ODbL terms.
