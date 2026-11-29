let
    Metadata = try Json.Document(File.Contents(RfmCsvPath & ".metadata.json")) otherwise null,
    ReadDate = (key as text) as nullable date =>
        try Date.FromText(Record.Field(Metadata, key), [Format = "yyyy-MM-dd", Culture = "en-US"]) otherwise null,
    Rows = #table(
        type table [
            #"latest sales week" = nullable date,
            #"window start" = nullable date,
            #"exclusive cutoff" = nullable date,
            #"last update" = datetime
        ],
        {{
            ReadDate("latest_sales_week"),
            ReadDate("window_start"),
            ReadDate("window_cutoff_exclusive"),
            DateTimeZone.RemoveZone(DateTimeZone.FixedUtcNow())
        }}
    )
in
    Rows
