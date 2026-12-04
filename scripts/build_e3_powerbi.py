"""Generate a comparison project in a new preview folder. The Desktop save is input."""

import csv
import json
from pathlib import Path
import re
import shutil
from datetime import datetime, timezone
from powerbi_model_checks import validate_table_names

ROOT = Path(__file__).resolve().parents[1]
PBI = ROOT / "powerbi"
EXPORTS = ROOT / "artifacts/e2/exports"
NAVY, TEAL, RED, BG, TEXT, MUTED = "#142D4E", "#007F86", "#BF4B45", "#F3F6FA", "#172B46", "#5D6F85"
MEASURES: dict[str, tuple[str, str, str]] = {}
VISUAL_ORDER: dict[str, int] = {}


def save(path: Path, content: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def measure(name: str, dax: str, fmt: str = '#,0.00;(#,0.00);–', folder: str = "Financial") -> None:
    MEASURES[name] = (dax, fmt, folder)


def write_table(model: Path, name: str, columns: dict[str, str], source: str, calculated: bool = False, extras: str = "") -> None:
    validate_table_names([name])
    lines = [f"table '{name}'", extras, ""]
    for column, kind in columns.items():
        lines += [f"\tcolumn '{column}'", f"\t\tdataType: {kind}",
                  "\t\tsummarizeBy: none", f"\t\tsourceColumn: {'[' + column + ']' if calculated else column}"]
        if kind == "dateTime":
            lines.append("\t\tformatString: yyyy-MM-dd")
        if column == "Anchor" or column.startswith("source_") or column.endswith("_cents"):
            lines.append("\t\tisHidden")
        if name == "Date" and column == "Date":
            lines.append("\t\tisKey")
        if name == "Date" and column == "YearMonth":
            lines.append("\t\tsortByColumn: MonthSort")
        if name == "Date" and column == "MonthName":
            lines.append("\t\tsortByColumn: MonthNumber")
        if name == "Profit Bridge" and column == "Stage":
            lines.append("\t\tsortByColumn: Sort")
        lines.append("")
    lines += [f"\tpartition '{name}' = {'calculated' if calculated else 'm'}", "\t\tmode: import", "\t\tsource ="]
    lines += ["\t\t\t" + line for line in source.splitlines()]
    lines += [""]
    (model / "tables").mkdir(exist_ok=True)
    (model / "tables" / f"{name}.tmdl").write_text("\n".join(lines), encoding="utf-8")


def semantic_model(model: Path) -> dict:
    tables = {"Sales": "fct_sales", "Customers": "dim_customers", "Products": "dim_products",
              "Regions": "dim_regions", "Channels": "dim_channels", "Promotions": "dim_promotions"}
    table_columns = {}
    for name, source_table in tables.items():
        with (EXPORTS / f"SYNTHETIC_{source_table}.csv").open(encoding="utf-8", newline="") as handle:
            headers = next(csv.reader(handle))
        # Processing UUIDs are technical lineage; retain them but hide via report usage.
        columns = {c: "dateTime" if c.endswith("_on") else "int64" if c.endswith("_cents") or c in
                   {"sold_quantity", "returned_quantity", "restocked_quantity", "source_row", "discount_bps"} else "string" for c in headers}
        types = ", ".join('{"' + c + '", ' + ("type date" if t == "dateTime" else "Int64.Type" if t == "int64" else "type text") + '}' for c, t in columns.items())
        source = f'''let
    Raw = if ConnectionMode = "PostgreSQL" then
        PostgreSQL.Database(PgServer, PgDatabase, [CreateNavigationProperties=false, CommandTimeout=#duration(0,0,2,0)]){{[Schema="e2_marts",Item="{source_table}"]}}[Data]
    else if ConnectionMode = "Verified CSV fallback" then
        Table.PromoteHeaders(Csv.Document(File.Contents(ExportFolder & "\\SYNTHETIC_{source_table}.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]), [PromoteAllScalars=true])
    else error "Choose PostgreSQL or Verified CSV fallback explicitly",
    Nullable = if Table.HasColumns(Raw, "promotion_id") then Table.ReplaceValue(Raw, "", null, Replacer.ReplaceValue, {{"promotion_id"}}) else Raw,
    Typed = Table.TransformColumnTypes(Nullable, {{{types}}}, "en-US")
in
    Typed'''
        write_table(model, name, columns, source)
        table_columns[name] = columns
    expressions = []
    for name, value in {"ConnectionMode": "PostgreSQL", "PgServer": "127.0.0.1:55432", "PgDatabase": "enterpriseiq", "ExportFolder": ""}.items():
        escaped = value.replace('"', '""')
        metadata = '[IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]'
        if name == "ConnectionMode":
            metadata = '[IsParameterQuery=true, List={"PostgreSQL", "Verified CSV fallback"}, DefaultValue="PostgreSQL", Type="Text", IsParameterQueryRequired=true]'
        expressions += [f'expression {name} = "{escaped}" meta {metadata}', ""]
    (model / "expressions.tmdl").write_text("\n".join(expressions), encoding="utf-8")
    write_table(model, "Date", {"Date": "dateTime", "Year": "int64", "MonthNumber": "int64", "MonthName": "string", "YearMonth": "string", "MonthStart": "dateTime", "MonthSort": "int64"},
        '''ADDCOLUMNS(
    CALENDAR(DATE(YEAR(MIN(Sales[ordered_on])),1,1), DATE(YEAR(MAX(Sales[ordered_on])),12,31)),
    "Year", YEAR([Date]), "MonthNumber", MONTH([Date]), "MonthName", FORMAT([Date],"MMM"),
    "YearMonth", FORMAT([Date],"yyyy-MM"), "MonthStart", DATE(YEAR([Date]),MONTH([Date]),1),
    "MonthSort", YEAR([Date])*100+MONTH([Date])
)''', True, "\tdataCategory: Time\n")
    write_table(model, "Profit Bridge", {"Stage": "string", "Sort": "int64"},
        'DATATABLE("Stage", STRING, "Sort", INTEGER, {{"Previous profit",1},{"Gross sales change",2},{"Discount change",3},{"Refund change",4},{"COGS change",5},{"Current profit",6}})', True)
    write_table(model, "Model Info", {"Source Mode": "string", "Data Label": "string"},
        'let Source = #table(type table [#"Source Mode"=text, #"Data Label"=text], {{ConnectionMode, "SYNTHETIC | EUR | order cohorts | returns observed through 15 Mar 2026"}}) in Source')
    currency = '€ #,0.00;(€ #,0.00);€ 0.00'
    for label, col in [("Gross Sales","gross_sales_cents"),("Discounts","discounts_cents"),("Merchandise Refunds","refunds_cents"),("Net Revenue","net_revenue_cents"),("Cost of Goods Sold","cogs_cents"),("Gross Profit","gross_profit_cents")]:
        measure(label, f'DIVIDE(SUM(Sales[{col}]),100)', currency)
    measure("Gross Margin %", "DIVIDE([Gross Profit],[Net Revenue])", "0.00%;(0.00%);0.00%")
    measure("Completed Orders", "DISTINCTCOUNT(Sales[order_id])", "#,0", "Customers & units")
    measure("Average Order Value", "DIVIDE([Net Revenue],[Completed Orders])", currency, "Customers & units")
    measure("Units Sold", "SUM(Sales[sold_quantity])", "#,0", "Customers & units")
    measure("Returned Units", "SUM(Sales[returned_quantity])", "#,0", "Customers & units")
    measure("Active Customers", "DISTINCTCOUNT(Sales[customer_id])", "#,0", "Customers & units")
    measure("Return Rate", "DIVIDE([Returned Units],[Units Sold])", "0.0%", "Customers & units")
    measure("Repeat Purchase Rate", "DIVIDE(COALESCE(COUNTROWS(FILTER(VALUES(Customers[customer_id]), CALCULATE([Completed Orders]) >= 2)), 0), [Active Customers])", "0.0%", "Customers & units")
    measure("Current Period", "VAR latestOrder = CALCULATE(MAX(Sales[ordered_on]), ALLSELECTED('Date'), ALLSELECTED(Customers), ALLSELECTED(Regions), ALLSELECTED(Channels), ALLSELECTED(Products), ALLSELECTED(Promotions)) RETURN IF(NOT ISBLANK(latestOrder), DATE(YEAR(latestOrder), MONTH(latestOrder), 1))", "MMM yyyy", "Period comparison")
    measure("Previous Period", "IF(NOT ISBLANK([Current Period]),EDATE([Current Period],-1))", "MMM yyyy", "Period comparison")
    scoped = ["Gross Sales","Discounts","Merchandise Refunds","Net Revenue","Cost of Goods Sold","Gross Profit","Gross Margin %","Completed Orders","Average Order Value","Active Customers","Repeat Purchase Rate","Return Rate","Units Sold"]
    for label in scoped:
        fmt = MEASURES[label][1]
        for prefix, period in [("Current", "Current Period"), ("Previous", "Previous Period")]:
            dax = f"VAR p=[{period}] RETURN IF(NOT ISBLANK(p),CALCULATE([{label}],FILTER(ALL('Date'),'Date'[Date]>=p && 'Date'[Date]<=EOMONTH(p,0))))"
            measure(prefix+" "+label, dax, fmt, "Period comparison")
    measure("Revenue Growth %", "IF(NOT ISBLANK([Previous Net Revenue]),DIVIDE([Current Net Revenue]-[Previous Net Revenue],[Previous Net Revenue]))", "0.0%;(0.0%);0.0%", "Period comparison")
    measure("Period-over-Period Change", "IF(NOT ISBLANK([Previous Net Revenue]),[Current Net Revenue]-[Previous Net Revenue])", currency, "Period comparison")
    measure("Gross Profit Change", "IF(NOT ISBLANK([Previous Gross Profit]),[Current Gross Profit]-[Previous Gross Profit])", currency, "Period comparison")
    measure("Gross Margin Percentage-Point Change", "IF(NOT ISBLANK([Previous Gross Margin %]),100*([Current Gross Margin %]-[Previous Gross Margin %]))", '0.00" pp";(0.00)" pp"', "Period comparison")
    for name, dim in [("Regional Contribution", "Regions"),("Channel Contribution", "Channels"),("Product Contribution", "Products")]:
        measure(name, f"DIVIDE([Current Net Revenue],CALCULATE([Current Net Revenue],ALLSELECTED({dim})))", "0.0%", "Contribution")
    for name, dax in {"Discount Rate":"DIVIDE([Current Discounts],[Current Gross Sales])", "Refund Value Rate":"DIVIDE([Current Merchandise Refunds],[Current Gross Sales]-[Current Discounts])", "COGS to Revenue":"DIVIDE([Current Cost of Goods Sold],[Current Net Revenue])"}.items():
        measure(name, dax, "0.0%", "Profitability drivers")
    measure("Bridge Amount", '''IF(NOT ISBLANK([Previous Gross Profit]),SWITCH(SELECTEDVALUE('Profit Bridge'[Sort]),
1,[Previous Gross Profit],2,[Current Gross Sales]-[Previous Gross Sales],
3,-([Current Discounts]-[Previous Discounts]),4,-([Current Merchandise Refunds]-[Previous Merchandise Refunds]),
5,-([Current Cost of Goods Sold]-[Previous Cost of Goods Sold]),6,[Current Gross Profit]))''', currency, "Profitability drivers")
    measure("Bridge Cumulative Profit", '''VAR s=SELECTEDVALUE('Profit Bridge'[Sort]) RETURN
IF(NOT ISBLANK([Previous Gross Profit]),IF(s=6,[Current Gross Profit],
[Previous Gross Profit]+SUMX(FILTER(ALL('Profit Bridge'),'Profit Bridge'[Sort]>1 && 'Profit Bridge'[Sort]<=s && 'Profit Bridge'[Sort]<6),CALCULATE([Bridge Amount]))))''', currency, "Profitability drivers")
    measure("Report Context", '''"SYNTHETIC  •  EUR  •  " & SELECTEDVALUE('Model Info'[Source Mode]) & "  •  Order cohorts; returns through 15 Mar 2026"''', "", "Report narrative")
    measure("Executive Observation", '''IF(ISBLANK([Current Period]),"No completed sales match this selection.",
"Latest cohort: " & FORMAT([Current Period],"MMM yyyy") & ". Net revenue " & FORMAT([Current Net Revenue],"€ #,0.00") &
"; gross profit " & FORMAT([Current Gross Profit],"€ #,0.00") & "; margin " & FORMAT([Current Gross Margin %],"0.00%") &
IF(ISBLANK([Previous Net Revenue]),". No prior-month sales for this selection.",". Revenue change " & FORMAT([Revenue Growth %],"0.0%") & "; margin movement " & FORMAT([Gross Margin Percentage-Point Change],"0.00") & " pp."))''', "", "Report narrative")
    measure("Verified Findings", '''IF(ISBLANK([Previous Gross Profit]),"Select a cohort with a populated prior month to investigate the accounting bridge.",
"VERIFIED ACCOUNTING MOVEMENT • Gross profit changed by " & FORMAT([Gross Profit Change],"€ #,0.00") &
". COGS changed by " & FORMAT([Current Cost of Goods Sold]-[Previous Cost of Goods Sold],"€ #,0.00") &
"; discounts by " & FORMAT([Current Discounts]-[Previous Discounts],"€ #,0.00") &
"; refunds by " & FORMAT([Current Merchandise Refunds]-[Previous Merchandise Refunds],"€ #,0.00") &
". These changes include volume and mix; they do not isolate causal effects." )''', "", "Report narrative")
    measure("Commercial Observation", '''IF(ISBLANK([Current Period]),"No completed customer activity for this selection.",
"CURRENT COHORT • " & FORMAT([Current Active Customers],"0") & " active customers; " & FORMAT([Current Completed Orders],"0") &
" orders; AOV " & FORMAT([Current Average Order Value],"€ #,0.00") & ". Repeat rate counts customers with at least two orders within this cohort; it is not retention or churn.")''', "", "Report narrative")
    write_table(model, "_Measures", {"Anchor": "int64"}, "#table(type table [Anchor=Int64.Type],{{1}})")
    path = model / "tables/_Measures.tmdl"
    text = path.read_text(encoding='utf-8-sig')
    blocks = []
    for name, (dax, fmt, folder) in MEASURES.items():
        blocks += [f"\tmeasure '{name}' =", *["\t\t\t"+line for line in dax.splitlines()], f"\t\tdisplayFolder: {folder}"]
        if fmt:
            blocks.append("\t\tformatString: " + fmt)
        blocks.append("")
    path.write_text(text.replace("\n\tcolumn", "\n"+"\n".join(blocks)+"\n\tcolumn", 1), encoding="utf-8")
    relationships = []
    for dim, key in [("Customers","customer_id"),("Products","product_id"),("Regions","region_id"),("Channels","channel_id"),("Promotions","promotion_id"),("Date","Date")]:
        relationships += [f"relationship Sales_{dim}", f"\tfromColumn: Sales.{'ordered_on' if dim == 'Date' else key}",
                          f"\ttoColumn: '{dim}'.{key}", "\tfromCardinality: many", "\ttoCardinality: one", "\tcrossFilteringBehavior: oneDirection", ""]
    (model / "relationships.tmdl").write_text("\n".join(relationships), encoding="utf-8")
    path = model / "model.tmdl"
    current = path.read_text(encoding="utf-8-sig")
    updated = re.sub(r"(?im)^ref table (?:'Measures'|Measures)[ \t]*$", "ref table _Measures", current)
    refs = {ref.strip("'") for ref in re.findall(r"^ref table (.+)$", updated, re.M)}
    for name in [*tables, "Date", "Profit Bridge", "Model Info", "_Measures"]:
        if name not in refs:
            updated = updated.rstrip() + f"\n\nref table '{name}'\n"
    if updated != current:
        path.write_text(updated, encoding="utf-8")
    return table_columns


def literal(value):
    return {"expr": {"Literal": {"Value": ("true" if value is True else "false" if value is False else str(value) if isinstance(value,(int,float)) else "'"+value.replace("'","''")+"'")}}}


def field(table, name, is_measure=False):
    expr = {"Measure" if is_measure else "Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}}
    return {"field": expr, "queryRef": table+"."+name, "nativeQueryRef": name}


def visual(page, name, kind, x, y, w, h, title, roles=None, objects=None):
    order = VISUAL_ORDER.get(str(page), 0) + 1
    VISUAL_ORDER[str(page)] = order
    data = {"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.5.0/schema.json",
            "name":name,"position":{"x":x,"y":y,"width":w,"height":h,"z":order,"tabOrder":order},
            "visual":{"visualType":kind,"drillFilterOtherVisuals":True,
                      "visualContainerObjects":{"title":[{"properties":{"show":literal(bool(title)),"text":literal(title),"fontColor":{"expr":{"Literal":{"Value":"'"+TEXT+"'"}}},"fontSize":literal(11)}}],
                         "background":[{"properties":{"show":literal(True),"color":{"solid":{"color":{"expr":{"Literal":{"Value":"'#FFFFFF'"}}}}},"transparency":literal(0)}}],
                         "border":[{"properties":{"show":literal(False)}}]}}}
    if roles:
        data["visual"]["query"]={"queryState":{role:{"projections":[field(*item) for item in fields]} for role,fields in roles.items()}}
    if objects:
        data["visual"]["objects"]=objects
    if kind == 'card' and roles and any(item[1] in {'Report Context','Executive Observation','Verified Findings','Commercial Observation'} for fields in roles.values() for item in fields):
        data['visual']['objects'] = {
            'labels': [{'properties': {'fontSize': literal(10), 'color': {'solid': {'color': literal(TEXT)}}}}],
            'wordWrap': [{'properties': {'show': literal(True)}}]
        }
    save(page/"visuals"/name/"visual.json",data)


def textbox(page,name,text,x,y,w,h,size=12,color=TEXT,bold=False):
    visual(page,name,"textbox",x,y,w,h,"",objects={"general":[{"properties":{"paragraphs":[{"textRuns":[{"value":text,"textStyle":{"fontFamily":"Segoe UI","fontSize":str(size)+"pt","color":color,"fontWeight":"bold" if bold else "normal"}}]}]}}]})
    p=page/"visuals"/name/"visual.json"; data=json.loads(p.read_text(encoding='utf-8-sig'));data["visual"]["visualContainerObjects"]["title"][0]["properties"]["show"]=literal(False);save(p,data)


def report_pages(pbi):
    report_definition = pbi / "EnterpriseIQ.Report/definition"
    VISUAL_ORDER.clear()
    pages=[("4c3c52847d7d700a3d55","Executive Performance Overview"),("e3_profitability","Profitability Investigation"),("e3_customer_channel","Customer & Channel Intelligence")]
    theme={"name":"EnterpriseIQ Executive","dataColors":[TEAL,NAVY,"#D4A642",RED,"#7294B0","#8B73A5"],"background":"#FFFFFF","foreground":TEXT,"tableAccent":TEAL,
           "textClasses":{"title":{"fontFace":"Segoe UI Semibold","fontSize":13,"color":TEXT},"label":{"fontFace":"Segoe UI","fontSize":11,"color":MUTED},"callout":{"fontFace":"Segoe UI Semibold","fontSize":28,"color":NAVY}},
           "visualStyles":{"*":{"*":{"labels":[{"color":{"solid":{"color":MUTED}},"fontSize":10}],"legend":[{"fontSize":10}],"visualHeader":[{"show":True}]}},
                           "card":{"*":{"labels":[{"fontSize":25,"color":{"solid":{"color":NAVY}}}],"categoryLabels":[{"show":False}],"wordWrap":[{"show":True}]}},
                           "page":{"*":{"background":[{"color":{"solid":{"color":BG}},"transparency":0}]}}}}
    save(pbi/"EnterpriseIQ.Report/StaticResources/RegisteredResources/EnterpriseIQTheme.json",theme)
    report=json.loads((report_definition/"report.json").read_text(encoding="utf-8-sig"))
    report["themeCollection"]["customTheme"]={"name":"EnterpriseIQTheme","reportVersionAtImport":{"visual":"2.5.0","report":"3.3.0","page":"2.1.0"},"type":"RegisteredResources"}
    report["resourcePackages"]=[p for p in report["resourcePackages"] if p["name"]!="RegisteredResources"]+[{"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":"EnterpriseIQTheme","path":"EnterpriseIQTheme.json","type":"CustomTheme"}]}]
    save(report_definition/"report.json",report)
    for index,(pid,title) in enumerate(pages):
        page=report_definition/"pages"/pid;page.mkdir(parents=True,exist_ok=True)
        save(page/"page.json",{"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json","name":pid,"displayName":title,"displayOption":"FitToPage","width":1440,"height":900})
        textbox(page,"e3_brand", "ENTERPRISEIQ  /  DECISION INTELLIGENCE",24,12,1000,30,12,TEAL,True)
        textbox(page,"e3_title",title,24,43,1080,48,25,NAVY,True)
        visual(page,"e3_context","card",24,93,1392,45,"",{"Values":[("_Measures","Report Context",True)]})
        for n,(table,col,label) in enumerate([("Date","YearMonth","Order cohort • select or clear"),("Regions","region_name","Sales region"),("Channels","channel_name","Sales channel")]):
            visual(page,"e3_slicer_"+str(n),"slicer",24+n*360,145,344,66,label,{"Values":[(table,col,False)]},
                   {"data":[{"properties":{"mode":literal("Dropdown")}}],"selection":[{"properties":{"singleSelect":literal(False)}}]})
        textbox(page,"e3_period_note","Cards show the latest active cohort in the selection. Trends show selected cohorts. Previous-month comparisons preserve business filters.",24,215,1392,26,10,MUTED)
        if index==0:
            cards=[("Current Net Revenue","Net revenue • latest cohort"),("Current Gross Profit","Gross profit • latest cohort"),("Current Gross Margin %","Gross margin • latest cohort"),("Current Completed Orders","Completed orders • latest cohort")]
        elif index==1:
            cards=[("Current Gross Margin %","Gross margin"),("Gross Margin Percentage-Point Change","Margin change vs previous month"),("Discount Rate","Discounts / gross sales"),("Refund Value Rate","Refunds / discounted sales")]
        else:
            cards=[("Current Active Customers","Active customers • latest cohort"),("Current Completed Orders","Completed orders"),("Current Average Order Value","Average order value"),("Current Repeat Purchase Rate","Repeat purchase rate • within cohort")]
        for n,(m,t) in enumerate(cards):
            visual(page,"e3_kpi_"+str(n),"card",24+n*352,247,336,105,t,{"Values":[("_Measures",m,True)]})
        if index==0:
            visual(page,"e3_revenue_trend","clusteredColumnChart",24,368,682,222,"Revenue and profit • selected order cohorts",{"Category":[("Date","YearMonth",False)],"Y":[("_Measures","Net Revenue",True),("_Measures","Gross Profit",True)]})
            visual(page,"e3_region","clusteredBarChart",722,368,694,222,"Regional net revenue and profit • latest cohort",{"Category":[("Regions","region_name",False)],"Y":[("_Measures","Current Net Revenue",True),("_Measures","Current Gross Profit",True)]})
            visual(page,"e3_channel","clusteredBarChart",24,606,682,195,"Channel performance • latest cohort",{"Category":[("Channels","channel_name",False)],"Y":[("_Measures","Current Net Revenue",True),("_Measures","Current Gross Profit",True)]})
            visual(page,"e3_product","tableEx",722,606,694,195,"Product economics • latest cohort",{"Values":[("Products","category",False),("_Measures","Current Net Revenue",True),("_Measures","Current Gross Profit",True),("_Measures","Current Gross Margin %",True)]})
            visual(page,"e3_observation","card",24,815,1392,62,"Calculated management observation",{"Values":[("_Measures","Executive Observation",True)]})
        elif index==1:
            visual(page,"e3_bridge","tableEx",24,368,682,230,"Exact profit bridge • previous to current cohort",{"Values":[("Profit Bridge","Stage",False),("_Measures","Bridge Amount",True),("_Measures","Bridge Cumulative Profit",True)]})
            visual(page,"e3_product_profit","tableEx",722,368,694,230,"Product profitability • latest cohort",{"Values":[("Products","product_name",False),("_Measures","Current Net Revenue",True),("_Measures","Current Cost of Goods Sold",True),("_Measures","Current Gross Profit",True),("_Measures","Current Gross Margin %",True)]})
            visual(page,"e3_costs","clusteredColumnChart",24,614,682,146,"Accounting components • selected cohorts",{"Category":[("Date","YearMonth",False)],"Y":[("_Measures","Cost of Goods Sold",True),("_Measures","Discounts",True),("_Measures","Merchandise Refunds",True)]})
            visual(page,"e3_segment_profit","tableEx",722,614,694,146,"Regional / channel profitability • latest cohort",{"Values":[("Regions","region_name",False),("Channels","channel_name",False),("_Measures","Current Gross Profit",True),("_Measures","Current Gross Margin %",True)]})
            visual(page,"e3_verified_findings","card",24,774,1392,65,"Calculated findings • accounting movements",{"Values":[("_Measures","Verified Findings",True)]})
            textbox(page,"e3_hypothesis","INVESTIGATE • Review supplier terms, promotion depth and return handling. These are hypotheses for testing; the accounting bridge includes volume/mix and does not establish causal effects.",24,850,1392,37,11,MUTED)
        else:
            visual(page,"e3_customer_table","tableEx",24,368,856,291,"Customer contribution and purchase patterns • latest cohort",{"Values":[("Customers","customer_id",False),("Customers","segment",False),("_Measures","Current Completed Orders",True),("_Measures","Current Net Revenue",True),("_Measures","Current Gross Profit",True),("_Measures","Current Average Order Value",True)]})
            visual(page,"e3_channel_customer","clusteredBarChart",896,368,520,291,"Channel commercial performance • latest cohort",{"Category":[("Channels","channel_name",False)],"Y":[("_Measures","Current Net Revenue",True),("_Measures","Current Gross Profit",True)]})
            visual(page,"e3_region_customer","tableEx",24,675,856,140,"Purchasing by sales region • latest cohort",{"Values":[("Regions","region_name",False),("_Measures","Current Active Customers",True),("_Measures","Current Average Order Value",True),("_Measures","Regional Contribution",True)]})
            visual(page,"e3_orders_trend","clusteredColumnChart",896,675,520,140,"Completed order pattern • selected cohorts",{"Category":[("Date","YearMonth",False)],"Y":[("_Measures","Completed Orders",True)]})
            visual(page,"e3_customer_observation","card",24,831,1392,48,"Commercial interpretation",{"Values":[("_Measures","Commercial Observation",True)]})
    save(report_definition/"pages/pages.json",{"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json","pageOrder":[p[0] for p in pages],"activePageName":pages[0][0]})


def main():
    if not (PBI/"EnterpriseIQ.pbip").is_file():
        raise ValueError("The genuine EnterpriseIQ PBIP must exist before authoring")
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    preview = ROOT / 'artifacts/e3/previews' / stamp / 'powerbi'
    if preview.resolve().is_relative_to(PBI.resolve()):
        raise ValueError("Preview destination resolves inside the working project")
    # copytree requires a fresh destination and copies file contents, not hard links.
    shutil.copytree(PBI, preview, ignore=shutil.ignore_patterns('.pbi'))
    model = preview / 'EnterpriseIQ.SemanticModel/definition'
    report = preview / 'EnterpriseIQ.Report/definition'
    existing_pages = json.loads((report/'pages/pages.json').read_text(encoding='utf-8-sig'))['pageOrder']
    if set(existing_pages) - {'4c3c52847d7d700a3d55','e3_profitability','e3_customer_channel'}:
        raise ValueError('Additional existing pages detected; review rather than replacing their order')
    for table in (model/"tables").glob('*.tmdl'):
        if table.stem not in {'Sales','Customers','Products','Regions','Channels','Promotions','Date','Profit Bridge','Model Info','_Measures'} and table.stem.casefold() != 'measures':
            raise ValueError(f"Unrecognized existing table {table.name}; refusing to overwrite project")
    legacy_table = model/'tables/Measures.tmdl'
    renamed_table = model/'tables/_Measures.tmdl'
    if legacy_table.exists() and renamed_table.exists():
        raise ValueError('Both legacy and renamed measure tables exist; review duplicates before regeneration')
    for item in (report/"pages").glob('*/visuals/*/visual.json'):
        if not item.parent.name.startswith('e3_'):
            raise ValueError(f"Existing user visual {item.parent.name}; review before authoring")
    for name in ['fct_sales','dim_customers','dim_products','dim_regions','dim_channels','dim_promotions']:
        if not (EXPORTS/f'SYNTHETIC_{name}.csv').is_file():
            raise ValueError(f"Missing verified E2 export {name}; regenerate E2 evidence first")
    if legacy_table.exists():
        legacy_table.rename(renamed_table)
    semantic_model(model)
    report_pages(preview)
    save(preview/"measure_catalog.json",{name:{"dax":v[0],"format":v[1],"folder":v[2]} for name,v in MEASURES.items()})
    print(json.dumps({"preview":str(preview),"measures":len(MEASURES),"status":"Comparison copy only. Review individual changes before applying them to the Desktop save."}))


if __name__ == '__main__':
    main()
