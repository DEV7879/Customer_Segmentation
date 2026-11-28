let
    Source = Csv.Document(
        File.Contents(RfmCsvPath),
        [Delimiter = ",", Columns = 11, Encoding = 65001, QuoteStyle = QuoteStyle.Csv, ExtraValues = ExtraValues.Error]
    ),
    Headers = Table.PromoteHeaders(Source),
    Typed = Table.TransformColumnTypes(
        Headers,
        {
            {"id", type text},
            {"country", type text},
            {"recency", Int64.Type},
            {"frequency", Int64.Type},
            {"monetary", Currency.Type},
            {"r", Int64.Type},
            {"f", Int64.Type},
            {"m", Int64.Type},
            {"rfm_score", type text},
            {"fm", Int64.Type},
            {"segment", type text}
        },
        "en-US"
    )
in
    Typed
