# build_pbip.py
# Purpose: generate the Power BI PROJECT (PBIP) for TradeLens Retail BI as text files, so the model and the
# dashboard are reviewable in Git: star schema (1 fact, 3 dimensions incl. a marked Date table, a separate
# measures table), explicit DAX measures with descriptions, and the one-page dashboard layout.
# Open powerbi/TradeLens_Retail.pbip in Power BI Desktop, enter the PostgreSQL credentials in the
# Power BI credentials dialog (never in a file), Refresh, then File > Save as > TradeLens_Retail.pbix.
# Run from the project root:  python powerbi/build_pbip.py

import json
import os
import shutil
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = 'TradeLens_Retail'
SM = os.path.join(HERE, f'{NAME}.SemanticModel')
RP = os.path.join(HERE, f'{NAME}.Report')
NS = uuid.UUID('6d1f6a2e-3b7c-4d0e-9a51-7c2b8e4f1a90')


def tag(*parts):
    """Deterministic lineage tags so re-running the builder does not create Git noise."""
    return str(uuid.uuid5(NS, '/'.join(parts)))


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write('\n')


# ------------------------------------------------------------------------------------------ model
def m_query(view, types):
    tlist = ', '.join(f'{{"{c}", {t}}}' for c, t in types)
    return [
        'let',
        '    Source = PostgreSQL.Database(DatabaseServer, DatabaseName, [CreateNavigationProperties=false]),',
        f'    View = Source{{[Schema="reporting",Item="{view}"]}}[Data],',
        f'    Typed = Table.TransformColumnTypes(View, {{{tlist}}}, "en-US")',
        'in',
        '    Typed',
    ]


M_TYPE = {'string': 'type text', 'int64': 'Int64.Type', 'decimal': 'Currency.Type', 'double': 'type number',
          'dateTime': 'type date', 'boolean': 'type logical'}


def table(name, view, cols, extra=None):
    columns = []
    for c in cols:
        cname, dtype = c[0], c[1]
        opts = c[2] if len(c) > 2 else {}
        col = {'name': cname, 'dataType': dtype, 'lineageTag': tag(name, cname), 'sourceColumn': cname,
               'summarizeBy': 'none'}
        if dtype == 'dateTime':
            col['formatString'] = 'yyyy-mm-dd'
            col['annotations'] = [{'name': 'UnderlyingDateTimeDataType', 'value': 'Date'}]
        if dtype == 'decimal':
            col['formatString'] = '#,0.00'
        col.update(opts)
        columns.append(col)
    t = {'name': name, 'lineageTag': tag(name), 'columns': columns,
         'partitions': [{'name': name, 'mode': 'import',
                         'source': {'type': 'm', 'expression': m_query(view, [(c[0], M_TYPE[c[1]]) for c in cols])}}]}
    if extra:
        t.update(extra)
    return t


H = {'isHidden': True}
fact = table('FactSales', 'fact_sales_line', [
    ('sale_line_id', 'string', H), ('transaction_id', 'string', H), ('date_key', 'dateTime', H),
    ('store_id', 'string', H), ('product_id', 'string', H),
    ('quantity', 'int64', H), ('returned_qty', 'int64', H), ('net_qty', 'int64', H),
    ('unit_price', 'decimal', H), ('unit_cost', 'decimal', H), ('discount_pct', 'double', H),
    ('is_discounted', 'int64', H), ('is_returned', 'int64', H),
    ('gross_amount', 'decimal', H), ('discount_amount', 'decimal', H), ('sales_amount', 'decimal', H),
    ('return_amount', 'decimal', H), ('net_sales_amount', 'decimal', H), ('cogs_amount', 'decimal', H),
    ('gross_margin_amount', 'decimal', H), ('return_margin_lost', 'decimal', H),
], {'description': 'Fact table. Grain: one row per sale line (sale_line_id). Source: reporting.fact_sales_line.'})

dim_date = table('DimDate', 'dim_date', [
    ('date_key', 'dateTime', {'isKey': True}),
    ('year_number', 'int64'), ('quarter_label', 'string'),
    ('month_number', 'int64', H), ('month_name', 'string', {'sortByColumn': 'month_number'}),
    ('year_month', 'string', {'sortByColumn': 'month_start'}), ('month_start', 'dateTime', H),
    ('day_of_week_number', 'int64', H), ('day_name', 'string', {'sortByColumn': 'day_of_week_number'}),
    ('is_weekend', 'boolean'),
], {'dataCategory': 'Time', 'description': 'Marked Date table, one row per day of 2025. Source: reporting.dim_date.'})

dim_store = table('DimStore', 'dim_store', [
    ('store_id', 'string', H), ('store_name', 'string'), ('store_label', 'string'), ('city', 'string'),
    ('region', 'string'), ('store_format', 'string'), ('channel', 'string'), ('open_date', 'dateTime'),
], {'description': 'One row per store. Source: reporting.dim_store.'})

dim_product = table('DimProduct', 'dim_product', [
    ('product_id', 'string', H), ('product_name', 'string'), ('category', 'string'),
    ('unit_cost', 'decimal'), ('list_price', 'decimal'), ('price_band', 'string'),
    ('list_margin_pct', 'double', {'formatString': '0.0%'}),
], {'description': 'One row per product with standard unit cost. Source: reporting.dim_product.'})

MEASURES = [
    # name, expression, format, description
    ('Net Sales', 'SUM ( FactSales[net_sales_amount] )', '#,0.00',
     'KPI-1. Sales after line discounts and after returns, in EGP. Blank when the filter has no sale lines.'),
    ('Gross Margin', 'SUM ( FactSales[gross_margin_amount] )', '#,0.00',
     'Net sales minus cost of the units kept by customers (returned units go back to stock), in EGP.'),
    ('Gross Margin %', 'DIVIDE ( [Gross Margin], [Net Sales] )', '0.00%',
     'KPI-2. Gross Margin / Net Sales. Safe divide: blank when Net Sales is blank or 0.'),
    ('Units Sold', 'SUM ( FactSales[quantity] )', '#,0', 'Units sold before returns.'),
    ('Units Returned', 'SUM ( FactSales[returned_qty] )', '#,0', 'Valid returned units, attributed to the sale month.'),
    ('Return Rate %', 'DIVIDE ( [Units Returned], [Units Sold] )', '0.00%',
     'KPI-3. Units Returned / Units Sold. Safe divide: blank when no units were sold.'),
    ('Baskets', 'DISTINCTCOUNT ( FactSales[transaction_id] )', '#,0',
     'Number of distinct till transactions (baskets). A fully returned basket still counts.'),
    ('Avg Basket Value', 'DIVIDE ( [Net Sales], [Baskets] )', '#,0.00',
     'KPI-4. Net Sales / Baskets, in EGP. Safe divide: blank when there are no baskets.'),
    ('Margin Lost to Returns', 'SUM ( FactSales[return_margin_lost] )', '#,0.00',
     'KPI-5. Margin given back by returns: refunded value minus the cost of the returned units, in EGP.'),
    ('Discount Amount', 'SUM ( FactSales[discount_amount] )', '#,0.00', 'Value of line discounts given, in EGP.'),
    ('Net Sales PM', 'CALCULATE ( [Net Sales], DATEADD ( DimDate[date_key], -1, MONTH ) )', '#,0.00',
     'Previous-period comparison: Net Sales of the previous month. Blank for January 2025 (no 2024 data).'),
    ('Net Sales MoM %', 'IF ( NOT ISBLANK ( [Net Sales PM] ), DIVIDE ( [Net Sales] - [Net Sales PM], [Net Sales PM] ) )',
     '+0.0%;-0.0%;0.0%', 'Month-over-month change of Net Sales. Blank when there is no previous month.'),
    ('Gross Margin % PM', 'CALCULATE ( [Gross Margin %], DATEADD ( DimDate[date_key], -1, MONTH ) )', '0.00%',
     'Gross Margin % of the previous month.'),
    ('Gross Margin % Change', 'IF ( NOT ISBLANK ( [Gross Margin % PM] ), [Gross Margin %] - [Gross Margin % PM] )',
     '+0.00%;-0.00%;0.00%', 'Change of Gross Margin % versus previous month, in percentage points.'),
]
measures_table = {
    'name': '_Measures', 'lineageTag': tag('_Measures'),
    'description': 'Measures table: every number on the dashboard comes from one of these explicit measures.',
    'columns': [{'name': 'Measure Group', 'dataType': 'string', 'isHidden': True, 'isNameInferred': False,
                 'lineageTag': tag('_Measures', 'col'), 'sourceColumn': '[Measure Group]', 'summarizeBy': 'none',
                 'type': 'calculatedTableColumn'}],
    'measures': [{'name': n, 'expression': e, 'formatString': f, 'description': d, 'lineageTag': tag('m', n)}
                 for n, e, f, d in MEASURES],
    'partitions': [{'name': '_Measures', 'mode': 'import',
                    'source': {'type': 'calculated', 'expression': 'DATATABLE ( "Measure Group", STRING, { { "KPI" } } )'}}],
}

model = {
    'compatibilityLevel': 1606,
    'model': {
        'culture': 'en-US',
        'dataAccessOptions': {'legacyRedirects': True, 'returnErrorValuesAsNull': True},
        'defaultPowerBIDataSourceVersion': 'powerBI_V3',
        'sourceQueryCulture': 'en-US',
        'annotations': [{'name': '__PBI_TimeIntelligenceEnabled', 'value': '0'},
                        {'name': 'PBI_ProTooling', 'value': '["DevMode","DaxQueryView_Desktop"]'}],
        'expressions': [
            {'name': 'DatabaseServer', 'kind': 'm', 'lineageTag': tag('p', 'server'),
             'annotations': [{'name': 'PBI_ResultType', 'value': 'Text'}],
             'expression': '"localhost:5432" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'},
            {'name': 'DatabaseName', 'kind': 'm', 'lineageTag': tag('p', 'db'),
             'annotations': [{'name': 'PBI_ResultType', 'value': 'Text'}],
             'expression': '"tradelens_retail" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'},
        ],
        'tables': [fact, dim_date, dim_store, dim_product, measures_table],
        'relationships': [
            {'name': tag('r', 'date'), 'fromTable': 'FactSales', 'fromColumn': 'date_key', 'toTable': 'DimDate', 'toColumn': 'date_key'},
            {'name': tag('r', 'store'), 'fromTable': 'FactSales', 'fromColumn': 'store_id', 'toTable': 'DimStore', 'toColumn': 'store_id'},
            {'name': tag('r', 'product'), 'fromTable': 'FactSales', 'fromColumn': 'product_id', 'toTable': 'DimProduct', 'toColumn': 'product_id'},
        ],
    },
}

# ------------------------------------------------------------------------------------------ report
def lit(v):
    return {'expr': {'Literal': {'Value': v}}}


def color(hexv):
    return {'solid': {'color': lit(f"'{hexv}'")}}


def measure(name, display=None):
    p = {'field': {'Measure': {'Expression': {'SourceRef': {'Entity': '_Measures'}}, 'Property': name}},
         'queryRef': f'_Measures.{name}', 'nativeQueryRef': name}
    if display:
        p['displayName'] = display
    return p


def column(table_, col, active=False, display=None):
    p = {'field': {'Column': {'Expression': {'SourceRef': {'Entity': table_}}, 'Property': col}},
         'queryRef': f'{table_}.{col}', 'nativeQueryRef': col}
    if display:
        p['displayName'] = display
    if active:
        p['active'] = True
    return p


def container(title, alt):
    return {
        'title': [{'properties': {'show': lit('true'), 'text': lit(f"'{title}'"), 'fontSize': lit('12D'),
                                  'fontColor': color('#16324F')}}],
        'background': [{'properties': {'show': lit('true'), 'color': color('#FFFFFF'), 'transparency': lit('0D')}}],
        'border': [{'properties': {'show': lit('false')}}],
        'general': [{'properties': {'altText': lit(f"'{alt}'")}}],
    }


def visual(name, vtype, pos, title, alt, query=None, objects=None, sort=None):
    x, y, w, h = pos
    v = {'visualType': vtype, 'visualContainerObjects': container(title, alt), 'drillFilterOtherVisuals': True}
    if query:
        v['query'] = {'queryState': query}
        if sort:
            v['query']['sortDefinition'] = {'sort': sort}
    if objects:
        v['objects'] = objects
    return name, {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.1.0/schema.json',
        'name': name, 'position': {'x': x, 'y': y, 'z': 0, 'height': h, 'width': w, 'tabOrder': 0}, 'visual': v}


def card(name, m, x, alt):
    return visual(name, 'card', (x, 168, 222, 108), m, alt, {'Values': {'projections': [measure(m)]}},
                  {'labels': [{'properties': {'color': color('#0B5563'), 'fontSize': lit('24D'),
                                              'labelDisplayUnits': lit('1D')}}],
                   'categoryLabels': [{'properties': {'show': lit('false')}}]})


def slicer(name, tbl, col, x, title, alt):
    return visual(name, 'slicer', (x, 84, 300, 70), title, alt,
                  {'Values': {'projections': [column(tbl, col, True)]}},
                  {'data': [{'properties': {'mode': lit("'Dropdown'")}}],
                   'header': [{'properties': {'show': lit('false')}}]})


def sort_measure(m, direction='Descending'):
    return [{'field': {'Measure': {'Expression': {'SourceRef': {'Entity': '_Measures'}}, 'Property': m}},
             'direction': direction}]


def sort_column(t, c, direction='Ascending'):
    return [{'field': {'Column': {'Expression': {'SourceRef': {'Entity': t}}, 'Property': c}}, 'direction': direction}]


LABELS_ON = {'labels': [{'properties': {'show': lit('true')}}]}

header = ('Header', {
    '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.1.0/schema.json',
    'name': 'Header', 'position': {'x': 20, 'y': 12, 'z': 0, 'height': 60, 'width': 1400, 'tabOrder': 0},
    'visual': {'visualType': 'textbox', 'drillFilterOtherVisuals': True,
               'visualContainerObjects': {'general': [{'properties': {'altText': lit(
                   "'Dashboard title: TradeLens Retail, net sales, margin and returns by store, category and month, 2025, synthetic data'")}}],
                   'background': [{'properties': {'show': lit('true'), 'color': color('#FFFFFF')}}]},
               'objects': {'general': [{'properties': {'paragraphs': [
                   {'textRuns': [{'value': 'TradeLens Retail  |  Sales are growing - is margin keeping up?  (2025, synthetic data)',
                                  'textStyle': {'fontFamily': 'Segoe UI', 'fontSize': '20pt', 'fontWeight': 'bold',
                                                'color': '#16324F'}}]},
                   {'textRuns': [{'value': 'Net sales after discounts and returns, EGP. Rates are shares of units or of net sales. Clear all slicers to compare with docs/reconciliation_log.md.',
                                  'textStyle': {'fontFamily': 'Segoe UI', 'fontSize': '10pt', 'color': '#44546A'}}]}]}}]}}})

visuals = [
    header,
    slicer('SlicerMonth', 'DimDate', 'year_month', 20, 'Month (sale date)', 'Slicer: filter the page by sale month'),
    slicer('SlicerRegion', 'DimStore', 'region', 335, 'Store region', 'Slicer: filter the page by store region'),
    slicer('SlicerCategory', 'DimProduct', 'category', 650, 'Product category', 'Slicer: filter the page by product category'),
    card('CardNetSales', 'Net Sales', 20, 'KPI card: net sales after discounts and returns in EGP'),
    card('CardGrossMarginPct', 'Gross Margin %', 255, 'KPI card: gross margin as a percent of net sales'),
    card('CardReturnRate', 'Return Rate %', 490, 'KPI card: returned units as a percent of units sold'),
    card('CardAvgBasket', 'Avg Basket Value', 725, 'KPI card: average net sales per basket in EGP'),
    card('CardBaskets', 'Baskets', 960, 'KPI card: number of baskets (till transactions)'),
    card('CardMarginLost', 'Margin Lost to Returns', 1195, 'KPI card: margin given back by returns in EGP'),
    visual('TrendCombo', 'lineClusteredColumnComboChart', (20, 292, 700, 310),
           'Q2  Net sales (columns) and gross margin % (line) by month',
           'Combo chart: monthly net sales in columns and gross margin percent as a line for 2025, months in calendar order',
           {'Category': {'projections': [column('DimDate', 'year_month', True, 'Month')]},
            'Y': {'projections': [measure('Net Sales')]},
            'Y2': {'projections': [measure('Gross Margin %')]}},
           LABELS_ON, sort_column('DimDate', 'year_month')),
    visual('BarMarginLostCategory', 'barChart', (735, 292, 685, 310),
           'Q3  Margin lost to returns by category (largest first)',
           'Bar chart: margin lost to returns in EGP for each product category, sorted from largest to smallest, values shown as labels',
           {'Category': {'projections': [column('DimProduct', 'category', True, 'Category')]},
            'Y': {'projections': [measure('Margin Lost to Returns')]}},
           LABELS_ON, sort_measure('Margin Lost to Returns')),
    visual('BarStoreGM', 'barChart', (20, 618, 360, 322),
           'Q1  Gross margin % by store (highest first)',
           'Bar chart: gross margin percent for each store, sorted from highest to lowest, values shown as labels',
           {'Category': {'projections': [column('DimStore', 'store_label', True, 'Store')]},
            'Y': {'projections': [measure('Gross Margin %')]}},
           LABELS_ON, sort_measure('Gross Margin %')),
    visual('TableMonthly', 'tableEx', (392, 618, 478, 322),
           'Q2  Month over month (previous-period comparison)',
           'Table: for each month, net sales, change versus previous month, gross margin percent and its change in points',
           {'Values': {'projections': [column('DimDate', 'year_month', display='Month'), measure('Net Sales'),
                                       measure('Net Sales MoM %', 'MoM %'), measure('Gross Margin %', 'GM %'),
                                       measure('Gross Margin % Change', 'GM % chg')]}},
           {'total': [{'properties': {'totals': lit('false')}}]}, sort_column('DimDate', 'year_month')),
    visual('TableCategory', 'tableEx', (882, 618, 538, 322),
           'Q1 Q3 Q4  Category detail (segment level, no personal data)',
           'Table: for each product category, net sales, gross margin percent, return rate, margin lost to returns and average basket value',
           {'Values': {'projections': [column('DimProduct', 'category', display='Category'), measure('Net Sales'),
                                       measure('Gross Margin %', 'GM %'), measure('Return Rate %', 'Return %'),
                                       measure('Margin Lost to Returns', 'Margin Lost'),
                                       measure('Avg Basket Value', 'Avg Basket')]}},
           None, sort_measure('Net Sales')),
]


def build():
    for d in (SM, RP):
        if os.path.isdir(d):
            shutil.rmtree(d)
    write_json(os.path.join(HERE, f'{NAME}.pbip'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json',
        'version': '1.0', 'artifacts': [{'report': {'path': f'{NAME}.Report'}}], 'settings': {'enableAutoRecovery': True}})
    write_json(os.path.join(SM, 'definition.pbism'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json',
        'version': '4.2', 'settings': {}})
    write_json(os.path.join(SM, '.platform'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json',
        'metadata': {'type': 'SemanticModel', 'displayName': NAME}, 'config': {'version': '2.0', 'logicalId': tag('sm')}})
    write_json(os.path.join(SM, 'model.bim'), model)
    write_json(os.path.join(RP, '.platform'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json',
        'metadata': {'type': 'Report', 'displayName': NAME}, 'config': {'version': '2.0', 'logicalId': tag('rp')}})
    write_json(os.path.join(RP, 'definition.pbir'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json',
        'version': '4.0', 'datasetReference': {'byPath': {'path': f'../{NAME}.SemanticModel'}}})
    d = os.path.join(RP, 'definition')
    write_json(os.path.join(d, 'version.json'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json',
        'version': '2.0.0'})
    write_json(os.path.join(d, 'report.json'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json',
        'themeCollection': {'baseTheme': {'name': 'CY24SU10', 'reportVersionAtImport': {'visual': '1.8.0', 'report': '2.0.0', 'page': '1.3.0'},
                                          'type': 'SharedResources'}},
        'resourcePackages': [{'name': 'SharedResources', 'type': 'SharedResources',
                              'items': [{'name': 'CY24SU10', 'path': 'BaseThemes/CY24SU10.json', 'type': 'BaseTheme'}]}],
        'settings': {'useStylableVisualContainerHeader': True, 'exportDataMode': 'AllowSummarized',
                     'defaultDrillFilterOtherVisuals': True}})
    write_json(os.path.join(d, 'pages', 'pages.json'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.0.0/schema.json',
        'pageOrder': ['Overview'], 'activePageName': 'Overview'})
    write_json(os.path.join(d, 'pages', 'Overview', 'page.json'), {
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.0.0/schema.json',
        'name': 'Overview', 'displayName': 'Sales and Margin Overview', 'displayOption': 'FitToPage',
        'height': 960, 'width': 1440,
        'objects': {'background': [{'properties': {'color': color('#F2F5F8'), 'transparency': lit('0D')}}]}})
    for vname, vjson in visuals:
        write_json(os.path.join(d, 'pages', 'Overview', 'visuals', vname, 'visual.json'), vjson)
    print(f'PBIP written: {len(model["model"]["tables"])} tables, {len(MEASURES)} measures, {len(visuals)} visuals')


if __name__ == '__main__':
    build()
