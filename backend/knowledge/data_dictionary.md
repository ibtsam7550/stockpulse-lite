# Project data dictionary (Online Retail II)
Fields: Invoice, StockCode, Description, Quantity, InvoiceDate, Price (GBP), Customer ID, Country.
Cleaning: removed duplicates, cancelled invoices (start with C), quantity or price <= 0, non-product stock codes, quantity > 10000 or price > 1000.
Rows without a customer ID count towards revenue but not customer analysis. The final month is partial and excluded from model training.
Meaning of the fields: Invoice = order number; StockCode = product code; Description = product name; Quantity = items on a line; InvoiceDate = date and time; Price = unit price in GBP; Customer ID = buyer; Country = buyer's country.
Derived fields: Revenue = Quantity x Price; Month, Weekday and Hour come from InvoiceDate.
Returns: cancellation invoices are removed, not subtracted, so revenue is gross sales.
The dataset has no category, cost, profit or stock fields. Forecasting: next-month product revenue from earlier months only, with a chronological split.

Dataset source: UCI Machine Learning Repository, https://archive.ics.uci.edu/dataset/502/online+retail+ii (CC BY 4.0). Creator: Daqing Chen.
