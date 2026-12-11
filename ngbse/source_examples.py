"""Illustrative source mappings. No domain rules in the engine or parser."""
from dataclasses import replace
from .public_catalogs import Catalog, Field
from .public_transport import Endpoint

# Official public register. Two representations of one origin, not independent evidence.
KEV = Catalog(
    endpoint=Endpoint("www.cisa.gov", "/sites/default/files/feeds/known_exploited_vulnerabilities.json"),
    publisher="CISA", origin="CISA KEV catalog", rows=("vulnerabilities",),
    row_id=("cveID",), version=("dateReleased",), version_format="iso8601", count=("count",),
    fields=(Field("knownRansomwareCampaignUse", ("knownRansomwareCampaignUse",)),
            Field("forensicTriage", ("forensicTriage",)), Field("dueDate", ("dueDate",))),
    metadata=(Field("count", ("count",), "integer"), Field("catalogVersion", ("catalogVersion",))),
)
KEV_ARCHIVE = replace(
    KEV,
    endpoint=Endpoint("raw.githubusercontent.com",
                      "/cisagov/kev-data/95d8a491b664e83433f42c1dbbec173a53182d21/known_exploited_vulnerabilities.json"),
    git_blob="71a2483bfd0a96181bbf35acd1b2782095843095",
)

# Independent domain: earth science. The version is the generated feed time,
# not the event time. The list is a moving window, not all earthquake history.
USGS = Catalog(
    endpoint=Endpoint("earthquake.usgs.gov", "/earthquakes/feed/v1.0/summary/all_day.geojson"),
    publisher="USGS", origin="USGS all-day GeoJSON summary",
    rows=("features",), row_id=("id",), version=("metadata", "generated"),
    version_format="unix_ms", count=("metadata", "count"),
    fields=(Field("magnitude", ("properties", "mag"), "number"),
            Field("place", ("properties", "place")),
            Field("event_time", ("properties", "time"), "integer")),
    metadata=(Field("count", ("metadata", "count"), "integer"),),
)
