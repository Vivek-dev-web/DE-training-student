// Day 48: Dataflow Gen2 query "suppliers". Source: the four pages in landing/suppliers/ (ADLS connector).
let
    Source = AzureStorage.DataLake("https://st<you>devcartwise.dfs.core.windows.net/landing/suppliers"),
    Pages = Table.SelectRows(Source, each Text.EndsWith([Name], ".json")),
    Parsed = Table.AddColumn(Pages, "json", each Json.Document([Content])),
    Rows = Table.ExpandListColumn(Table.SelectColumns(Table.AddColumn(Parsed, "data", each [json][data]), {"data"}), "data"),
    Expanded = Table.ExpandRecordColumn(Rows, "data", {"supplier_id", "supplier_name", "address", "payment_terms_days", "rating"}),
    Address = Table.ExpandRecordColumn(Expanded, "address", {"city", "state", "country"}),
    Trimmed = Table.TransformColumns(Address, {{"supplier_name", Text.Trim, type text}}),
    Typed = Table.TransformColumnTypes(Trimmed, {{"supplier_id", type text}, {"payment_terms_days", Int64.Type}, {"rating", type number}}),
    Deduped = Table.Distinct(Typed, {"supplier_id"})
in
    Deduped
// Destination: lakehouse lh_cartwise, table suppliers, replace. Expected 80 rows.
