"""
DataForge AI — df_reference_master Generator

Multi-sheet ISO reference data workbook for ERP data conversion:

  Sheet 1: ISO_3166_1_Countries    — ISO 3166-1 country codes, names, regions
  Sheet 2: ISO_3166_2_Subdivisions — ISO 3166-2 state/province codes (key countries)
  Sheet 3: ISO_4217_Currencies     — ISO 4217 active currency codes
  Sheet 4: ISO_639_1_Languages     — ISO 639-1 language codes
  Sheet 5: Phone_Formats           — ITU-T E.164 phone number formats per country
  Sheet 6: Postal_Code_Formats     — Country-specific postal/ZIP/PIN code formats
  Sheet 7: Tax_ID_Formats          — Country-specific tax identification numbers
  Sheet 8: UOM_Standards           — UNECE Rec 20 / ISO 80000 Units of Measure
  Sheet 9: Summary                 — Counts and metadata

All codes follow their respective ISO standards.
Designed for import as Global Reference Tables in DFMiner.
"""
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ═══════════════════════════════════════════════════════════════════════════
# STYLES
# ═══════════════════════════════════════════════════════════════════════════

HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_ALIGN = Alignment(horizontal="center", vertical="center", wrap_text=True)
DATA_FONT = Font(name="Calibri", size=10)
CENTER = Alignment(horizontal="center")
BORDER = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)


def write_sheet(ws, headers, data, widths, center_cols=None, freeze="A2"):
    """Write headers + data rows with consistent styling."""
    center_cols = center_cols or set()

    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = HEADER_ALIGN
        cell.border = BORDER

    for row_idx, row in enumerate(data, 2):
        for col_idx, value in enumerate(row, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=value)
            cell.font = DATA_FONT
            cell.border = BORDER
            if col_idx in center_cols:
                cell.alignment = CENTER

    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.freeze_panes = freeze
    last_col = get_column_letter(len(headers))
    ws.auto_filter.ref = f"A1:{last_col}{len(data) + 1}"


# ═══════════════════════════════════════════════════════════════════════════
# SHEET 1: ISO 3166-1 COUNTRIES
# ═══════════════════════════════════════════════════════════════════════════

COUNTRY_HEADERS = [
    "COUNTRY_CODE_A2",       # ISO 3166-1 alpha-2
    "COUNTRY_CODE_A3",       # ISO 3166-1 alpha-3
    "NUMERIC_CODE",          # ISO 3166-1 numeric
    "COUNTRY_NAME",          # Short name (English)
    "OFFICIAL_NAME",         # Full official name
    "REGION",                # Continent / macro region
    "SUB_REGION",            # UN M49 sub-region
    "INTERMEDIATE_REGION",   # UN M49 intermediate region
    "CAPITAL",               # Capital city
    "CURRENCY_CODE",         # ISO 4217 alpha (cross-ref to Sheet 3)
    "DIALING_CODE",          # ITU-T E.164 prefix
    "TLD",                   # ccTLD
    "ORACLE_TERRITORY_CODE", # Oracle Fusion territory = alpha-2
    "ADDRESS_STYLE",         # Oracle Fusion address format
    "IS_EU_MEMBER",          # Y/N
    "IS_UN_MEMBER",          # Y/N
    "IS_INDEPENDENT",        # Sovereign state Y/N
    "DEVELOPED_STATUS",      # IMF: Developed / Developing
    "PRIMARY_LANGUAGE_CODE", # ISO 639-1 (cross-ref to Sheet 4)
]
COUNTRY_WIDTHS = [18,18,14,40,50,12,35,20,35,16,14,8,22,16,14,14,16,16,22]

# fmt: off
# (a2, a3, num, name, official, region, sub, inter, capital, ccy, dial, tld, oracle_terr, addr_style, eu, un, indep, dev, lang)
COUNTRIES = [
    ("AF","AFG","004","Afghanistan","Islamic Republic of Afghanistan","Asia","Southern Asia","","Kabul","AFN","+93",".af","AF","DYNAMIC","N","Y","Y","Developing","ps"),
    ("AL","ALB","008","Albania","Republic of Albania","Europe","Southern Europe","","Tirana","ALL","+355",".al","AL","DYNAMIC","N","Y","Y","Developing","sq"),
    ("DZ","DZA","012","Algeria","People's Democratic Republic of Algeria","Africa","Northern Africa","","Algiers","DZD","+213",".dz","DZ","DYNAMIC","N","Y","Y","Developing","ar"),
    ("AD","AND","020","Andorra","Principality of Andorra","Europe","Southern Europe","","Andorra la Vella","EUR","+376",".ad","AD","DYNAMIC","N","Y","Y","Developed","ca"),
    ("AO","AGO","024","Angola","Republic of Angola","Africa","Middle Africa","","Luanda","AOA","+244",".ao","AO","DYNAMIC","N","Y","Y","Developing","pt"),
    ("AG","ATG","028","Antigua and Barbuda","Antigua and Barbuda","Americas","Caribbean","Caribbean","St. John's","XCD","+1-268",".ag","AG","DYNAMIC","N","Y","Y","Developing","en"),
    ("AR","ARG","032","Argentina","Argentine Republic","Americas","South America","South America","Buenos Aires","ARS","+54",".ar","AR","DYNAMIC","N","Y","Y","Developing","es"),
    ("AM","ARM","051","Armenia","Republic of Armenia","Asia","Western Asia","","Yerevan","AMD","+374",".am","AM","DYNAMIC","N","Y","Y","Developing","hy"),
    ("AU","AUS","036","Australia","Commonwealth of Australia","Oceania","Australia and New Zealand","","Canberra","AUD","+61",".au","AU","AU","N","Y","Y","Developed","en"),
    ("AT","AUT","040","Austria","Republic of Austria","Europe","Western Europe","","Vienna","EUR","+43",".at","AT","EU","Y","Y","Y","Developed","de"),
    ("AZ","AZE","031","Azerbaijan","Republic of Azerbaijan","Asia","Western Asia","","Baku","AZN","+994",".az","AZ","DYNAMIC","N","Y","Y","Developing","az"),
    ("BS","BHS","044","Bahamas","Commonwealth of The Bahamas","Americas","Caribbean","Caribbean","Nassau","BSD","+1-242",".bs","BS","DYNAMIC","N","Y","Y","Developing","en"),
    ("BH","BHR","048","Bahrain","Kingdom of Bahrain","Asia","Western Asia","","Manama","BHD","+973",".bh","BH","DYNAMIC","N","Y","Y","Developing","ar"),
    ("BD","BGD","050","Bangladesh","People's Republic of Bangladesh","Asia","Southern Asia","","Dhaka","BDT","+880",".bd","BD","DYNAMIC","N","Y","Y","Developing","bn"),
    ("BB","BRB","052","Barbados","Barbados","Americas","Caribbean","Caribbean","Bridgetown","BBD","+1-246",".bb","BB","DYNAMIC","N","Y","Y","Developing","en"),
    ("BY","BLR","112","Belarus","Republic of Belarus","Europe","Eastern Europe","","Minsk","BYN","+375",".by","BY","DYNAMIC","N","Y","Y","Developing","be"),
    ("BE","BEL","056","Belgium","Kingdom of Belgium","Europe","Western Europe","","Brussels","EUR","+32",".be","BE","EU","Y","Y","Y","Developed","nl"),
    ("BZ","BLZ","084","Belize","Belize","Americas","Central America","Central America","Belmopan","BZD","+501",".bz","BZ","DYNAMIC","N","Y","Y","Developing","en"),
    ("BJ","BEN","204","Benin","Republic of Benin","Africa","Western Africa","","Porto-Novo","XOF","+229",".bj","BJ","DYNAMIC","N","Y","Y","Developing","fr"),
    ("BT","BTN","064","Bhutan","Kingdom of Bhutan","Asia","Southern Asia","","Thimphu","BTN","+975",".bt","BT","DYNAMIC","N","Y","Y","Developing","dz"),
    ("BO","BOL","068","Bolivia","Plurinational State of Bolivia","Americas","South America","South America","Sucre","BOB","+591",".bo","BO","DYNAMIC","N","Y","Y","Developing","es"),
    ("BA","BIH","070","Bosnia and Herzegovina","Bosnia and Herzegovina","Europe","Southern Europe","","Sarajevo","BAM","+387",".ba","BA","DYNAMIC","N","Y","Y","Developing","bs"),
    ("BW","BWA","072","Botswana","Republic of Botswana","Africa","Southern Africa","","Gaborone","BWP","+267",".bw","BW","DYNAMIC","N","Y","Y","Developing","en"),
    ("BR","BRA","076","Brazil","Federative Republic of Brazil","Americas","South America","South America","Brasilia","BRL","+55",".br","BR","BR","N","Y","Y","Developing","pt"),
    ("BN","BRN","096","Brunei Darussalam","Brunei Darussalam","Asia","South-Eastern Asia","","Bandar Seri Begawan","BND","+673",".bn","BN","DYNAMIC","N","Y","Y","Developing","ms"),
    ("BG","BGR","100","Bulgaria","Republic of Bulgaria","Europe","Eastern Europe","","Sofia","BGN","+359",".bg","BG","EU","Y","Y","Y","Developing","bg"),
    ("BF","BFA","854","Burkina Faso","Burkina Faso","Africa","Western Africa","","Ouagadougou","XOF","+226",".bf","BF","DYNAMIC","N","Y","Y","Developing","fr"),
    ("BI","BDI","108","Burundi","Republic of Burundi","Africa","Eastern Africa","","Gitega","BIF","+257",".bi","BI","DYNAMIC","N","Y","Y","Developing","fr"),
    ("CV","CPV","132","Cabo Verde","Republic of Cabo Verde","Africa","Western Africa","","Praia","CVE","+238",".cv","CV","DYNAMIC","N","Y","Y","Developing","pt"),
    ("KH","KHM","116","Cambodia","Kingdom of Cambodia","Asia","South-Eastern Asia","","Phnom Penh","KHR","+855",".kh","KH","DYNAMIC","N","Y","Y","Developing","km"),
    ("CM","CMR","120","Cameroon","Republic of Cameroon","Africa","Middle Africa","","Yaounde","XAF","+237",".cm","CM","DYNAMIC","N","Y","Y","Developing","fr"),
    ("CA","CAN","124","Canada","Canada","Americas","Northern America","","Ottawa","CAD","+1",".ca","CA","CA","N","Y","Y","Developed","en"),
    ("CF","CAF","140","Central African Republic","Central African Republic","Africa","Middle Africa","","Bangui","XAF","+236",".cf","CF","DYNAMIC","N","Y","Y","Developing","fr"),
    ("TD","TCD","148","Chad","Republic of Chad","Africa","Middle Africa","","N'Djamena","XAF","+235",".td","TD","DYNAMIC","N","Y","Y","Developing","fr"),
    ("CL","CHL","152","Chile","Republic of Chile","Americas","South America","South America","Santiago","CLP","+56",".cl","CL","DYNAMIC","N","Y","Y","Developing","es"),
    ("CN","CHN","156","China","People's Republic of China","Asia","Eastern Asia","","Beijing","CNY","+86",".cn","CN","CN","N","Y","Y","Developing","zh"),
    ("CO","COL","170","Colombia","Republic of Colombia","Americas","South America","South America","Bogota","COP","+57",".co","CO","DYNAMIC","N","Y","Y","Developing","es"),
    ("KM","COM","174","Comoros","Union of the Comoros","Africa","Eastern Africa","","Moroni","KMF","+269",".km","KM","DYNAMIC","N","Y","Y","Developing","ar"),
    ("CG","COG","178","Congo","Republic of the Congo","Africa","Middle Africa","","Brazzaville","XAF","+242",".cg","CG","DYNAMIC","N","Y","Y","Developing","fr"),
    ("CD","COD","180","Congo (Democratic Republic)","Democratic Republic of the Congo","Africa","Middle Africa","","Kinshasa","CDF","+243",".cd","CD","DYNAMIC","N","Y","Y","Developing","fr"),
    ("CR","CRI","188","Costa Rica","Republic of Costa Rica","Americas","Central America","Central America","San Jose","CRC","+506",".cr","CR","DYNAMIC","N","Y","Y","Developing","es"),
    ("CI","CIV","384","Cote d'Ivoire","Republic of Cote d'Ivoire","Africa","Western Africa","","Yamoussoukro","XOF","+225",".ci","CI","DYNAMIC","N","Y","Y","Developing","fr"),
    ("HR","HRV","191","Croatia","Republic of Croatia","Europe","Southern Europe","","Zagreb","EUR","+385",".hr","HR","EU","Y","Y","Y","Developed","hr"),
    ("CU","CUB","192","Cuba","Republic of Cuba","Americas","Caribbean","Caribbean","Havana","CUP","+53",".cu","CU","DYNAMIC","N","Y","Y","Developing","es"),
    ("CY","CYP","196","Cyprus","Republic of Cyprus","Europe","Western Asia","","Nicosia","EUR","+357",".cy","CY","EU","Y","Y","Y","Developed","el"),
    ("CZ","CZE","203","Czechia","Czech Republic","Europe","Eastern Europe","","Prague","CZK","+420",".cz","CZ","EU","Y","Y","Y","Developed","cs"),
    ("DK","DNK","208","Denmark","Kingdom of Denmark","Europe","Northern Europe","","Copenhagen","DKK","+45",".dk","DK","EU","Y","Y","Y","Developed","da"),
    ("DJ","DJI","262","Djibouti","Republic of Djibouti","Africa","Eastern Africa","","Djibouti","DJF","+253",".dj","DJ","DYNAMIC","N","Y","Y","Developing","fr"),
    ("DM","DMA","212","Dominica","Commonwealth of Dominica","Americas","Caribbean","Caribbean","Roseau","XCD","+1-767",".dm","DM","DYNAMIC","N","Y","Y","Developing","en"),
    ("DO","DOM","214","Dominican Republic","Dominican Republic","Americas","Caribbean","Caribbean","Santo Domingo","DOP","+1-809",".do","DO","DYNAMIC","N","Y","Y","Developing","es"),
    ("EC","ECU","218","Ecuador","Republic of Ecuador","Americas","South America","South America","Quito","USD","+593",".ec","EC","DYNAMIC","N","Y","Y","Developing","es"),
    ("EG","EGY","818","Egypt","Arab Republic of Egypt","Africa","Northern Africa","","Cairo","EGP","+20",".eg","EG","DYNAMIC","N","Y","Y","Developing","ar"),
    ("SV","SLV","222","El Salvador","Republic of El Salvador","Americas","Central America","Central America","San Salvador","USD","+503",".sv","SV","DYNAMIC","N","Y","Y","Developing","es"),
    ("GQ","GNQ","226","Equatorial Guinea","Republic of Equatorial Guinea","Africa","Middle Africa","","Malabo","XAF","+240",".gq","GQ","DYNAMIC","N","Y","Y","Developing","es"),
    ("ER","ERI","232","Eritrea","State of Eritrea","Africa","Eastern Africa","","Asmara","ERN","+291",".er","ER","DYNAMIC","N","Y","Y","Developing","ti"),
    ("EE","EST","233","Estonia","Republic of Estonia","Europe","Northern Europe","","Tallinn","EUR","+372",".ee","EE","EU","Y","Y","Y","Developed","et"),
    ("SZ","SWZ","748","Eswatini","Kingdom of Eswatini","Africa","Southern Africa","","Mbabane","SZL","+268",".sz","SZ","DYNAMIC","N","Y","Y","Developing","en"),
    ("ET","ETH","231","Ethiopia","Federal Democratic Republic of Ethiopia","Africa","Eastern Africa","","Addis Ababa","ETB","+251",".et","ET","DYNAMIC","N","Y","Y","Developing","am"),
    ("FJ","FJI","242","Fiji","Republic of Fiji","Oceania","Melanesia","","Suva","FJD","+679",".fj","FJ","DYNAMIC","N","Y","Y","Developing","en"),
    ("FI","FIN","246","Finland","Republic of Finland","Europe","Northern Europe","","Helsinki","EUR","+358",".fi","FI","EU","Y","Y","Y","Developed","fi"),
    ("FR","FRA","250","France","French Republic","Europe","Western Europe","","Paris","EUR","+33",".fr","FR","EU","Y","Y","Y","Developed","fr"),
    ("GA","GAB","266","Gabon","Gabonese Republic","Africa","Middle Africa","","Libreville","XAF","+241",".ga","GA","DYNAMIC","N","Y","Y","Developing","fr"),
    ("GM","GMB","270","Gambia","Republic of The Gambia","Africa","Western Africa","","Banjul","GMD","+220",".gm","GM","DYNAMIC","N","Y","Y","Developing","en"),
    ("GE","GEO","268","Georgia","Georgia","Asia","Western Asia","","Tbilisi","GEL","+995",".ge","GE","DYNAMIC","N","Y","Y","Developing","ka"),
    ("DE","DEU","276","Germany","Federal Republic of Germany","Europe","Western Europe","","Berlin","EUR","+49",".de","DE","EU","Y","Y","Y","Developed","de"),
    ("GH","GHA","288","Ghana","Republic of Ghana","Africa","Western Africa","","Accra","GHS","+233",".gh","GH","DYNAMIC","N","Y","Y","Developing","en"),
    ("GR","GRC","300","Greece","Hellenic Republic","Europe","Southern Europe","","Athens","EUR","+30",".gr","GR","EU","Y","Y","Y","Developed","el"),
    ("GD","GRD","308","Grenada","Grenada","Americas","Caribbean","Caribbean","St. George's","XCD","+1-473",".gd","GD","DYNAMIC","N","Y","Y","Developing","en"),
    ("GT","GTM","320","Guatemala","Republic of Guatemala","Americas","Central America","Central America","Guatemala City","GTQ","+502",".gt","GT","DYNAMIC","N","Y","Y","Developing","es"),
    ("GN","GIN","324","Guinea","Republic of Guinea","Africa","Western Africa","","Conakry","GNF","+224",".gn","GN","DYNAMIC","N","Y","Y","Developing","fr"),
    ("GW","GNB","624","Guinea-Bissau","Republic of Guinea-Bissau","Africa","Western Africa","","Bissau","XOF","+245",".gw","GW","DYNAMIC","N","Y","Y","Developing","pt"),
    ("GY","GUY","328","Guyana","Co-operative Republic of Guyana","Americas","South America","South America","Georgetown","GYD","+592",".gy","GY","DYNAMIC","N","Y","Y","Developing","en"),
    ("HT","HTI","332","Haiti","Republic of Haiti","Americas","Caribbean","Caribbean","Port-au-Prince","HTG","+509",".ht","HT","DYNAMIC","N","Y","Y","Developing","fr"),
    ("HN","HND","340","Honduras","Republic of Honduras","Americas","Central America","Central America","Tegucigalpa","HNL","+504",".hn","HN","DYNAMIC","N","Y","Y","Developing","es"),
    ("HU","HUN","348","Hungary","Hungary","Europe","Eastern Europe","","Budapest","HUF","+36",".hu","HU","EU","Y","Y","Y","Developed","hu"),
    ("IS","ISL","352","Iceland","Republic of Iceland","Europe","Northern Europe","","Reykjavik","ISK","+354",".is","IS","DYNAMIC","N","Y","Y","Developed","is"),
    ("IN","IND","356","India","Republic of India","Asia","Southern Asia","","New Delhi","INR","+91",".in","IN","IN","N","Y","Y","Developing","hi"),
    ("ID","IDN","360","Indonesia","Republic of Indonesia","Asia","South-Eastern Asia","","Jakarta","IDR","+62",".id","ID","DYNAMIC","N","Y","Y","Developing","id"),
    ("IR","IRN","364","Iran","Islamic Republic of Iran","Asia","Southern Asia","","Tehran","IRR","+98",".ir","IR","DYNAMIC","N","Y","Y","Developing","fa"),
    ("IQ","IRQ","368","Iraq","Republic of Iraq","Asia","Western Asia","","Baghdad","IQD","+964",".iq","IQ","DYNAMIC","N","Y","Y","Developing","ar"),
    ("IE","IRL","372","Ireland","Ireland","Europe","Northern Europe","","Dublin","EUR","+353",".ie","IE","EU","Y","Y","Y","Developed","en"),
    ("IL","ISR","376","Israel","State of Israel","Asia","Western Asia","","Jerusalem","ILS","+972",".il","IL","DYNAMIC","N","Y","Y","Developed","he"),
    ("IT","ITA","380","Italy","Italian Republic","Europe","Southern Europe","","Rome","EUR","+39",".it","IT","EU","Y","Y","Y","Developed","it"),
    ("JM","JAM","388","Jamaica","Jamaica","Americas","Caribbean","Caribbean","Kingston","JMD","+1-876",".jm","JM","DYNAMIC","N","Y","Y","Developing","en"),
    ("JP","JPN","392","Japan","Japan","Asia","Eastern Asia","","Tokyo","JPY","+81",".jp","JP","JP","N","Y","Y","Developed","ja"),
    ("JO","JOR","400","Jordan","Hashemite Kingdom of Jordan","Asia","Western Asia","","Amman","JOD","+962",".jo","JO","DYNAMIC","N","Y","Y","Developing","ar"),
    ("KZ","KAZ","398","Kazakhstan","Republic of Kazakhstan","Asia","Central Asia","","Astana","KZT","+7",".kz","KZ","DYNAMIC","N","Y","Y","Developing","kk"),
    ("KE","KEN","404","Kenya","Republic of Kenya","Africa","Eastern Africa","","Nairobi","KES","+254",".ke","KE","DYNAMIC","N","Y","Y","Developing","sw"),
    ("KI","KIR","296","Kiribati","Republic of Kiribati","Oceania","Micronesia","","Tarawa","AUD","+686",".ki","KI","DYNAMIC","N","Y","Y","Developing","en"),
    ("KP","PRK","408","Korea (North)","Democratic People's Republic of Korea","Asia","Eastern Asia","","Pyongyang","KPW","+850",".kp","KP","DYNAMIC","N","Y","Y","Developing","ko"),
    ("KR","KOR","410","Korea (South)","Republic of Korea","Asia","Eastern Asia","","Seoul","KRW","+82",".kr","KR","KR","N","Y","Y","Developed","ko"),
    ("KW","KWT","414","Kuwait","State of Kuwait","Asia","Western Asia","","Kuwait City","KWD","+965",".kw","KW","DYNAMIC","N","Y","Y","Developing","ar"),
    ("KG","KGZ","417","Kyrgyzstan","Kyrgyz Republic","Asia","Central Asia","","Bishkek","KGS","+996",".kg","KG","DYNAMIC","N","Y","Y","Developing","ky"),
    ("LA","LAO","418","Lao PDR","Lao People's Democratic Republic","Asia","South-Eastern Asia","","Vientiane","LAK","+856",".la","LA","DYNAMIC","N","Y","Y","Developing","lo"),
    ("LV","LVA","428","Latvia","Republic of Latvia","Europe","Northern Europe","","Riga","EUR","+371",".lv","LV","EU","Y","Y","Y","Developed","lv"),
    ("LB","LBN","422","Lebanon","Lebanese Republic","Asia","Western Asia","","Beirut","LBP","+961",".lb","LB","DYNAMIC","N","Y","Y","Developing","ar"),
    ("LS","LSO","426","Lesotho","Kingdom of Lesotho","Africa","Southern Africa","","Maseru","LSL","+266",".ls","LS","DYNAMIC","N","Y","Y","Developing","en"),
    ("LR","LBR","430","Liberia","Republic of Liberia","Africa","Western Africa","","Monrovia","LRD","+231",".lr","LR","DYNAMIC","N","Y","Y","Developing","en"),
    ("LY","LBY","434","Libya","State of Libya","Africa","Northern Africa","","Tripoli","LYD","+218",".ly","LY","DYNAMIC","N","Y","Y","Developing","ar"),
    ("LI","LIE","438","Liechtenstein","Principality of Liechtenstein","Europe","Western Europe","","Vaduz","CHF","+423",".li","LI","DYNAMIC","N","Y","Y","Developed","de"),
    ("LT","LTU","440","Lithuania","Republic of Lithuania","Europe","Northern Europe","","Vilnius","EUR","+370",".lt","LT","EU","Y","Y","Y","Developed","lt"),
    ("LU","LUX","442","Luxembourg","Grand Duchy of Luxembourg","Europe","Western Europe","","Luxembourg","EUR","+352",".lu","LU","EU","Y","Y","Y","Developed","fr"),
    ("MG","MDG","450","Madagascar","Republic of Madagascar","Africa","Eastern Africa","","Antananarivo","MGA","+261",".mg","MG","DYNAMIC","N","Y","Y","Developing","mg"),
    ("MW","MWI","454","Malawi","Republic of Malawi","Africa","Eastern Africa","","Lilongwe","MWK","+265",".mw","MW","DYNAMIC","N","Y","Y","Developing","en"),
    ("MY","MYS","458","Malaysia","Malaysia","Asia","South-Eastern Asia","","Kuala Lumpur","MYR","+60",".my","MY","DYNAMIC","N","Y","Y","Developing","ms"),
    ("MV","MDV","462","Maldives","Republic of Maldives","Asia","Southern Asia","","Male","MVR","+960",".mv","MV","DYNAMIC","N","Y","Y","Developing","dv"),
    ("ML","MLI","466","Mali","Republic of Mali","Africa","Western Africa","","Bamako","XOF","+223",".ml","ML","DYNAMIC","N","Y","Y","Developing","fr"),
    ("MT","MLT","470","Malta","Republic of Malta","Europe","Southern Europe","","Valletta","EUR","+356",".mt","MT","EU","Y","Y","Y","Developed","mt"),
    ("MH","MHL","584","Marshall Islands","Republic of the Marshall Islands","Oceania","Micronesia","","Majuro","USD","+692",".mh","MH","DYNAMIC","N","Y","Y","Developing","en"),
    ("MR","MRT","478","Mauritania","Islamic Republic of Mauritania","Africa","Western Africa","","Nouakchott","MRU","+222",".mr","MR","DYNAMIC","N","Y","Y","Developing","ar"),
    ("MU","MUS","480","Mauritius","Republic of Mauritius","Africa","Eastern Africa","","Port Louis","MUR","+230",".mu","MU","DYNAMIC","N","Y","Y","Developing","en"),
    ("MX","MEX","484","Mexico","United Mexican States","Americas","Central America","Central America","Mexico City","MXN","+52",".mx","MX","DYNAMIC","N","Y","Y","Developing","es"),
    ("FM","FSM","583","Micronesia","Federated States of Micronesia","Oceania","Micronesia","","Palikir","USD","+691",".fm","FM","DYNAMIC","N","Y","Y","Developing","en"),
    ("MD","MDA","498","Moldova","Republic of Moldova","Europe","Eastern Europe","","Chisinau","MDL","+373",".md","MD","DYNAMIC","N","Y","Y","Developing","ro"),
    ("MC","MCO","492","Monaco","Principality of Monaco","Europe","Western Europe","","Monaco","EUR","+377",".mc","MC","DYNAMIC","N","Y","Y","Developed","fr"),
    ("MN","MNG","496","Mongolia","Mongolia","Asia","Eastern Asia","","Ulaanbaatar","MNT","+976",".mn","MN","DYNAMIC","N","Y","Y","Developing","mn"),
    ("ME","MNE","499","Montenegro","Montenegro","Europe","Southern Europe","","Podgorica","EUR","+382",".me","ME","DYNAMIC","N","Y","Y","Developing","sr"),
    ("MA","MAR","504","Morocco","Kingdom of Morocco","Africa","Northern Africa","","Rabat","MAD","+212",".ma","MA","DYNAMIC","N","Y","Y","Developing","ar"),
    ("MZ","MOZ","508","Mozambique","Republic of Mozambique","Africa","Eastern Africa","","Maputo","MZN","+258",".mz","MZ","DYNAMIC","N","Y","Y","Developing","pt"),
    ("MM","MMR","104","Myanmar","Republic of the Union of Myanmar","Asia","South-Eastern Asia","","Naypyidaw","MMK","+95",".mm","MM","DYNAMIC","N","Y","Y","Developing","my"),
    ("NA","NAM","516","Namibia","Republic of Namibia","Africa","Southern Africa","","Windhoek","NAD","+264",".na","NA","DYNAMIC","N","Y","Y","Developing","en"),
    ("NR","NRU","520","Nauru","Republic of Nauru","Oceania","Micronesia","","Yaren","AUD","+674",".nr","NR","DYNAMIC","N","Y","Y","Developing","en"),
    ("NP","NPL","524","Nepal","Federal Democratic Republic of Nepal","Asia","Southern Asia","","Kathmandu","NPR","+977",".np","NP","DYNAMIC","N","Y","Y","Developing","ne"),
    ("NL","NLD","528","Netherlands","Kingdom of the Netherlands","Europe","Western Europe","","Amsterdam","EUR","+31",".nl","NL","EU","Y","Y","Y","Developed","nl"),
    ("NZ","NZL","554","New Zealand","New Zealand","Oceania","Australia and New Zealand","","Wellington","NZD","+64",".nz","NZ","NZ","N","Y","Y","Developed","en"),
    ("NI","NIC","558","Nicaragua","Republic of Nicaragua","Americas","Central America","Central America","Managua","NIO","+505",".ni","NI","DYNAMIC","N","Y","Y","Developing","es"),
    ("NE","NER","562","Niger","Republic of Niger","Africa","Western Africa","","Niamey","XOF","+227",".ne","NE","DYNAMIC","N","Y","Y","Developing","fr"),
    ("NG","NGA","566","Nigeria","Federal Republic of Nigeria","Africa","Western Africa","","Abuja","NGN","+234",".ng","NG","DYNAMIC","N","Y","Y","Developing","en"),
    ("MK","MKD","807","North Macedonia","Republic of North Macedonia","Europe","Southern Europe","","Skopje","MKD","+389",".mk","MK","DYNAMIC","N","Y","Y","Developing","mk"),
    ("NO","NOR","578","Norway","Kingdom of Norway","Europe","Northern Europe","","Oslo","NOK","+47",".no","NO","DYNAMIC","N","Y","Y","Developed","no"),
    ("OM","OMN","512","Oman","Sultanate of Oman","Asia","Western Asia","","Muscat","OMR","+968",".om","OM","DYNAMIC","N","Y","Y","Developing","ar"),
    ("PK","PAK","586","Pakistan","Islamic Republic of Pakistan","Asia","Southern Asia","","Islamabad","PKR","+92",".pk","PK","DYNAMIC","N","Y","Y","Developing","ur"),
    ("PW","PLW","585","Palau","Republic of Palau","Oceania","Micronesia","","Ngerulmud","USD","+680",".pw","PW","DYNAMIC","N","Y","Y","Developing","en"),
    ("PS","PSE","275","Palestine","State of Palestine","Asia","Western Asia","","Ramallah","ILS","+970",".ps","PS","DYNAMIC","N","N","N","Developing","ar"),
    ("PA","PAN","591","Panama","Republic of Panama","Americas","Central America","Central America","Panama City","PAB","+507",".pa","PA","DYNAMIC","N","Y","Y","Developing","es"),
    ("PG","PNG","598","Papua New Guinea","Independent State of Papua New Guinea","Oceania","Melanesia","","Port Moresby","PGK","+675",".pg","PG","DYNAMIC","N","Y","Y","Developing","en"),
    ("PY","PRY","600","Paraguay","Republic of Paraguay","Americas","South America","South America","Asuncion","PYG","+595",".py","PY","DYNAMIC","N","Y","Y","Developing","es"),
    ("PE","PER","604","Peru","Republic of Peru","Americas","South America","South America","Lima","PEN","+51",".pe","PE","DYNAMIC","N","Y","Y","Developing","es"),
    ("PH","PHL","608","Philippines","Republic of the Philippines","Asia","South-Eastern Asia","","Manila","PHP","+63",".ph","PH","DYNAMIC","N","Y","Y","Developing","tl"),
    ("PL","POL","616","Poland","Republic of Poland","Europe","Eastern Europe","","Warsaw","PLN","+48",".pl","PL","EU","Y","Y","Y","Developed","pl"),
    ("PT","PRT","620","Portugal","Portuguese Republic","Europe","Southern Europe","","Lisbon","EUR","+351",".pt","PT","EU","Y","Y","Y","Developed","pt"),
    ("QA","QAT","634","Qatar","State of Qatar","Asia","Western Asia","","Doha","QAR","+974",".qa","QA","DYNAMIC","N","Y","Y","Developing","ar"),
    ("RO","ROU","642","Romania","Romania","Europe","Eastern Europe","","Bucharest","RON","+40",".ro","RO","EU","Y","Y","Y","Developing","ro"),
    ("RU","RUS","643","Russian Federation","Russian Federation","Europe","Eastern Europe","","Moscow","RUB","+7",".ru","RU","DYNAMIC","N","Y","Y","Developing","ru"),
    ("RW","RWA","646","Rwanda","Republic of Rwanda","Africa","Eastern Africa","","Kigali","RWF","+250",".rw","RW","DYNAMIC","N","Y","Y","Developing","rw"),
    ("KN","KNA","659","Saint Kitts and Nevis","Federation of Saint Kitts and Nevis","Americas","Caribbean","Caribbean","Basseterre","XCD","+1-869",".kn","KN","DYNAMIC","N","Y","Y","Developing","en"),
    ("LC","LCA","662","Saint Lucia","Saint Lucia","Americas","Caribbean","Caribbean","Castries","XCD","+1-758",".lc","LC","DYNAMIC","N","Y","Y","Developing","en"),
    ("VC","VCT","670","Saint Vincent and the Grenadines","Saint Vincent and the Grenadines","Americas","Caribbean","Caribbean","Kingstown","XCD","+1-784",".vc","VC","DYNAMIC","N","Y","Y","Developing","en"),
    ("WS","WSM","882","Samoa","Independent State of Samoa","Oceania","Polynesia","","Apia","WST","+685",".ws","WS","DYNAMIC","N","Y","Y","Developing","sm"),
    ("SM","SMR","674","San Marino","Republic of San Marino","Europe","Southern Europe","","San Marino","EUR","+378",".sm","SM","DYNAMIC","N","Y","Y","Developed","it"),
    ("ST","STP","678","Sao Tome and Principe","Democratic Republic of Sao Tome and Principe","Africa","Middle Africa","","Sao Tome","STN","+239",".st","ST","DYNAMIC","N","Y","Y","Developing","pt"),
    ("SA","SAU","682","Saudi Arabia","Kingdom of Saudi Arabia","Asia","Western Asia","","Riyadh","SAR","+966",".sa","SA","SA","N","Y","Y","Developing","ar"),
    ("SN","SEN","686","Senegal","Republic of Senegal","Africa","Western Africa","","Dakar","XOF","+221",".sn","SN","DYNAMIC","N","Y","Y","Developing","fr"),
    ("RS","SRB","688","Serbia","Republic of Serbia","Europe","Southern Europe","","Belgrade","RSD","+381",".rs","RS","DYNAMIC","N","Y","Y","Developing","sr"),
    ("SC","SYC","690","Seychelles","Republic of Seychelles","Africa","Eastern Africa","","Victoria","SCR","+248",".sc","SC","DYNAMIC","N","Y","Y","Developing","fr"),
    ("SL","SLE","694","Sierra Leone","Republic of Sierra Leone","Africa","Western Africa","","Freetown","SLE","+232",".sl","SL","DYNAMIC","N","Y","Y","Developing","en"),
    ("SG","SGP","702","Singapore","Republic of Singapore","Asia","South-Eastern Asia","","Singapore","SGD","+65",".sg","SG","SG","N","Y","Y","Developed","en"),
    ("SK","SVK","703","Slovakia","Slovak Republic","Europe","Eastern Europe","","Bratislava","EUR","+421",".sk","SK","EU","Y","Y","Y","Developed","sk"),
    ("SI","SVN","705","Slovenia","Republic of Slovenia","Europe","Southern Europe","","Ljubljana","EUR","+386",".si","SI","EU","Y","Y","Y","Developed","sl"),
    ("SB","SLB","090","Solomon Islands","Solomon Islands","Oceania","Melanesia","","Honiara","SBD","+677",".sb","SB","DYNAMIC","N","Y","Y","Developing","en"),
    ("SO","SOM","706","Somalia","Federal Republic of Somalia","Africa","Eastern Africa","","Mogadishu","SOS","+252",".so","SO","DYNAMIC","N","Y","Y","Developing","so"),
    ("ZA","ZAF","710","South Africa","Republic of South Africa","Africa","Southern Africa","","Pretoria","ZAR","+27",".za","ZA","ZA","N","Y","Y","Developing","zu"),
    ("SS","SSD","728","South Sudan","Republic of South Sudan","Africa","Eastern Africa","","Juba","SSP","+211",".ss","SS","DYNAMIC","N","Y","Y","Developing","en"),
    ("ES","ESP","724","Spain","Kingdom of Spain","Europe","Southern Europe","","Madrid","EUR","+34",".es","ES","EU","Y","Y","Y","Developed","es"),
    ("LK","LKA","144","Sri Lanka","Democratic Socialist Republic of Sri Lanka","Asia","Southern Asia","","Sri Jayawardenepura Kotte","LKR","+94",".lk","LK","DYNAMIC","N","Y","Y","Developing","si"),
    ("SD","SDN","729","Sudan","Republic of the Sudan","Africa","Northern Africa","","Khartoum","SDG","+249",".sd","SD","DYNAMIC","N","Y","Y","Developing","ar"),
    ("SR","SUR","740","Suriname","Republic of Suriname","Americas","South America","South America","Paramaribo","SRD","+597",".sr","SR","DYNAMIC","N","Y","Y","Developing","nl"),
    ("SE","SWE","752","Sweden","Kingdom of Sweden","Europe","Northern Europe","","Stockholm","SEK","+46",".se","SE","EU","Y","Y","Y","Developed","sv"),
    ("CH","CHE","756","Switzerland","Swiss Confederation","Europe","Western Europe","","Bern","CHF","+41",".ch","CH","CH","N","Y","Y","Developed","de"),
    ("SY","SYR","760","Syrian Arab Republic","Syrian Arab Republic","Asia","Western Asia","","Damascus","SYP","+963",".sy","SY","DYNAMIC","N","Y","Y","Developing","ar"),
    ("TW","TWN","158","Taiwan","Taiwan","Asia","Eastern Asia","","Taipei","TWD","+886",".tw","TW","DYNAMIC","N","N","N","Developed","zh"),
    ("TJ","TJK","762","Tajikistan","Republic of Tajikistan","Asia","Central Asia","","Dushanbe","TJS","+992",".tj","TJ","DYNAMIC","N","Y","Y","Developing","tg"),
    ("TZ","TZA","834","Tanzania","United Republic of Tanzania","Africa","Eastern Africa","","Dodoma","TZS","+255",".tz","TZ","DYNAMIC","N","Y","Y","Developing","sw"),
    ("TH","THA","764","Thailand","Kingdom of Thailand","Asia","South-Eastern Asia","","Bangkok","THB","+66",".th","TH","DYNAMIC","N","Y","Y","Developing","th"),
    ("TL","TLS","626","Timor-Leste","Democratic Republic of Timor-Leste","Asia","South-Eastern Asia","","Dili","USD","+670",".tl","TL","DYNAMIC","N","Y","Y","Developing","pt"),
    ("TG","TGO","768","Togo","Togolese Republic","Africa","Western Africa","","Lome","XOF","+228",".tg","TG","DYNAMIC","N","Y","Y","Developing","fr"),
    ("TO","TON","776","Tonga","Kingdom of Tonga","Oceania","Polynesia","","Nuku'alofa","TOP","+676",".to","TO","DYNAMIC","N","Y","Y","Developing","to"),
    ("TT","TTO","780","Trinidad and Tobago","Republic of Trinidad and Tobago","Americas","Caribbean","Caribbean","Port of Spain","TTD","+1-868",".tt","TT","DYNAMIC","N","Y","Y","Developing","en"),
    ("TN","TUN","788","Tunisia","Republic of Tunisia","Africa","Northern Africa","","Tunis","TND","+216",".tn","TN","DYNAMIC","N","Y","Y","Developing","ar"),
    ("TR","TUR","792","Turkey","Republic of Turkey","Asia","Western Asia","","Ankara","TRY","+90",".tr","TR","DYNAMIC","N","Y","Y","Developing","tr"),
    ("TM","TKM","795","Turkmenistan","Turkmenistan","Asia","Central Asia","","Ashgabat","TMT","+993",".tm","TM","DYNAMIC","N","Y","Y","Developing","tk"),
    ("TV","TUV","798","Tuvalu","Tuvalu","Oceania","Polynesia","","Funafuti","AUD","+688",".tv","TV","DYNAMIC","N","Y","Y","Developing","en"),
    ("UG","UGA","800","Uganda","Republic of Uganda","Africa","Eastern Africa","","Kampala","UGX","+256",".ug","UG","DYNAMIC","N","Y","Y","Developing","en"),
    ("UA","UKR","804","Ukraine","Ukraine","Europe","Eastern Europe","","Kyiv","UAH","+380",".ua","UA","DYNAMIC","N","Y","Y","Developing","uk"),
    ("AE","ARE","784","United Arab Emirates","United Arab Emirates","Asia","Western Asia","","Abu Dhabi","AED","+971",".ae","AE","AE","N","Y","Y","Developing","ar"),
    ("GB","GBR","826","United Kingdom","United Kingdom of Great Britain and Northern Ireland","Europe","Northern Europe","","London","GBP","+44",".uk","GB","GB","N","Y","Y","Developed","en"),
    ("US","USA","840","United States of America","United States of America","Americas","Northern America","","Washington D.C.","USD","+1",".us","US","US","N","Y","Y","Developed","en"),
    ("UY","URY","858","Uruguay","Eastern Republic of Uruguay","Americas","South America","South America","Montevideo","UYU","+598",".uy","UY","DYNAMIC","N","Y","Y","Developing","es"),
    ("UZ","UZB","860","Uzbekistan","Republic of Uzbekistan","Asia","Central Asia","","Tashkent","UZS","+998",".uz","UZ","DYNAMIC","N","Y","Y","Developing","uz"),
    ("VU","VUT","548","Vanuatu","Republic of Vanuatu","Oceania","Melanesia","","Port Vila","VUV","+678",".vu","VU","DYNAMIC","N","Y","Y","Developing","bi"),
    ("VA","VAT","336","Vatican City","Vatican City State","Europe","Southern Europe","","Vatican City","EUR","+39-06",".va","VA","DYNAMIC","N","N","Y","Developed","it"),
    ("VE","VEN","862","Venezuela","Bolivarian Republic of Venezuela","Americas","South America","South America","Caracas","VES","+58",".ve","VE","DYNAMIC","N","Y","Y","Developing","es"),
    ("VN","VNM","704","Viet Nam","Socialist Republic of Viet Nam","Asia","South-Eastern Asia","","Hanoi","VND","+84",".vn","VN","DYNAMIC","N","Y","Y","Developing","vi"),
    ("YE","YEM","887","Yemen","Republic of Yemen","Asia","Western Asia","","Sana'a","YER","+967",".ye","YE","DYNAMIC","N","Y","Y","Developing","ar"),
    ("ZM","ZMB","894","Zambia","Republic of Zambia","Africa","Eastern Africa","","Lusaka","ZMW","+260",".zm","ZM","DYNAMIC","N","Y","Y","Developing","en"),
    ("ZW","ZWE","716","Zimbabwe","Republic of Zimbabwe","Africa","Eastern Africa","","Harare","ZWL","+263",".zw","ZW","DYNAMIC","N","Y","Y","Developing","en"),
    # Key territories (common in ERP address data)
    ("HK","HKG","344","Hong Kong","Hong Kong SAR, China","Asia","Eastern Asia","","Hong Kong","HKD","+852",".hk","HK","HK","N","N","N","Developed","zh"),
    ("MO","MAC","446","Macao","Macao SAR, China","Asia","Eastern Asia","","Macao","MOP","+853",".mo","MO","DYNAMIC","N","N","N","Developing","zh"),
    ("PR","PRI","630","Puerto Rico","Commonwealth of Puerto Rico","Americas","Caribbean","Caribbean","San Juan","USD","+1-787",".pr","PR","US","N","N","N","Developing","es"),
    ("GU","GUM","316","Guam","Territory of Guam","Oceania","Micronesia","","Hagatna","USD","+1-671",".gu","GU","US","N","N","N","Developing","en"),
    ("VI","VIR","850","US Virgin Islands","United States Virgin Islands","Americas","Caribbean","Caribbean","Charlotte Amalie","USD","+1-340",".vi","VI","US","N","N","N","Developing","en"),
    ("BM","BMU","060","Bermuda","Bermuda","Americas","Northern America","","Hamilton","BMD","+1-441",".bm","BM","DYNAMIC","N","N","N","Developed","en"),
    ("KY","CYM","136","Cayman Islands","Cayman Islands","Americas","Caribbean","Caribbean","George Town","KYD","+1-345",".ky","KY","DYNAMIC","N","N","N","Developed","en"),
    ("GI","GIB","292","Gibraltar","Gibraltar","Europe","Southern Europe","","Gibraltar","GIP","+350",".gi","GI","DYNAMIC","N","N","N","Developed","en"),
    ("JE","JEY","832","Jersey","Bailiwick of Jersey","Europe","Northern Europe","","Saint Helier","GBP","+44-1534",".je","JE","DYNAMIC","N","N","N","Developed","en"),
    ("IM","IMN","833","Isle of Man","Isle of Man","Europe","Northern Europe","","Douglas","GBP","+44-1624",".im","IM","DYNAMIC","N","N","N","Developed","en"),
    ("XK","XKX","383","Kosovo","Republic of Kosovo","Europe","Southern Europe","","Pristina","EUR","+383",".xk","XK","DYNAMIC","N","N","N","Developing","sq"),
]
# fmt: on

# ═══════════════════════════════════════════════════════════════════════════
# SHEET 2: ISO 3166-2 SUBDIVISIONS (US, CA, AU, IN, GB, DE, FR, BR, CN, MX, AE, SA, JP)
# Key countries for Oracle Fusion address validation
# ═══════════════════════════════════════════════════════════════════════════

SUBDIV_HEADERS = [
    "SUBDIVISION_CODE",  # ISO 3166-2 code (e.g., US-CA)
    "COUNTRY_CODE_A2",   # Parent country alpha-2
    "SUBDIVISION_NAME",  # Official name
    "SUBDIVISION_TYPE",  # State, Province, Territory, etc.
    "ORACLE_STATE_CODE", # Oracle Fusion state/province code
]
SUBDIV_WIDTHS = [20, 18, 40, 20, 22]

# fmt: off
SUBDIVISIONS = [
    # United States (50 states + DC + territories)
    ("US-AL","US","Alabama","State","AL"),("US-AK","US","Alaska","State","AK"),("US-AZ","US","Arizona","State","AZ"),
    ("US-AR","US","Arkansas","State","AR"),("US-CA","US","California","State","CA"),("US-CO","US","Colorado","State","CO"),
    ("US-CT","US","Connecticut","State","CT"),("US-DE","US","Delaware","State","DE"),("US-FL","US","Florida","State","FL"),
    ("US-GA","US","Georgia","State","GA"),("US-HI","US","Hawaii","State","HI"),("US-ID","US","Idaho","State","ID"),
    ("US-IL","US","Illinois","State","IL"),("US-IN","US","Indiana","State","IN"),("US-IA","US","Iowa","State","IA"),
    ("US-KS","US","Kansas","State","KS"),("US-KY","US","Kentucky","State","KY"),("US-LA","US","Louisiana","State","LA"),
    ("US-ME","US","Maine","State","ME"),("US-MD","US","Maryland","State","MD"),("US-MA","US","Massachusetts","State","MA"),
    ("US-MI","US","Michigan","State","MI"),("US-MN","US","Minnesota","State","MN"),("US-MS","US","Mississippi","State","MS"),
    ("US-MO","US","Missouri","State","MO"),("US-MT","US","Montana","State","MT"),("US-NE","US","Nebraska","State","NE"),
    ("US-NV","US","Nevada","State","NV"),("US-NH","US","New Hampshire","State","NH"),("US-NJ","US","New Jersey","State","NJ"),
    ("US-NM","US","New Mexico","State","NM"),("US-NY","US","New York","State","NY"),("US-NC","US","North Carolina","State","NC"),
    ("US-ND","US","North Dakota","State","ND"),("US-OH","US","Ohio","State","OH"),("US-OK","US","Oklahoma","State","OK"),
    ("US-OR","US","Oregon","State","OR"),("US-PA","US","Pennsylvania","State","PA"),("US-RI","US","Rhode Island","State","RI"),
    ("US-SC","US","South Carolina","State","SC"),("US-SD","US","South Dakota","State","SD"),("US-TN","US","Tennessee","State","TN"),
    ("US-TX","US","Texas","State","TX"),("US-UT","US","Utah","State","UT"),("US-VT","US","Vermont","State","VT"),
    ("US-VA","US","Virginia","State","VA"),("US-WA","US","Washington","State","WA"),("US-WV","US","West Virginia","State","WV"),
    ("US-WI","US","Wisconsin","State","WI"),("US-WY","US","Wyoming","State","WY"),("US-DC","US","District of Columbia","District","DC"),
    # Canada (13 provinces & territories)
    ("CA-AB","CA","Alberta","Province","AB"),("CA-BC","CA","British Columbia","Province","BC"),("CA-MB","CA","Manitoba","Province","MB"),
    ("CA-NB","CA","New Brunswick","Province","NB"),("CA-NL","CA","Newfoundland and Labrador","Province","NL"),("CA-NS","CA","Nova Scotia","Province","NS"),
    ("CA-ON","CA","Ontario","Province","ON"),("CA-PE","CA","Prince Edward Island","Province","PE"),("CA-QC","CA","Quebec","Province","QC"),
    ("CA-SK","CA","Saskatchewan","Province","SK"),("CA-NT","CA","Northwest Territories","Territory","NT"),("CA-NU","CA","Nunavut","Territory","NU"),
    ("CA-YT","CA","Yukon","Territory","YT"),
    # Australia (6 states + 2 territories)
    ("AU-ACT","AU","Australian Capital Territory","Territory","ACT"),("AU-NSW","AU","New South Wales","State","NSW"),
    ("AU-NT","AU","Northern Territory","Territory","NT"),("AU-QLD","AU","Queensland","State","QLD"),
    ("AU-SA","AU","South Australia","State","SA"),("AU-TAS","AU","Tasmania","State","TAS"),
    ("AU-VIC","AU","Victoria","State","VIC"),("AU-WA","AU","Western Australia","State","WA"),
    # India (28 states + 8 UTs)
    ("IN-AN","IN","Andaman and Nicobar Islands","Union Territory","AN"),("IN-AP","IN","Andhra Pradesh","State","AP"),
    ("IN-AR","IN","Arunachal Pradesh","State","AR"),("IN-AS","IN","Assam","State","AS"),
    ("IN-BR","IN","Bihar","State","BR"),("IN-CH","IN","Chandigarh","Union Territory","CH"),
    ("IN-CT","IN","Chhattisgarh","State","CT"),("IN-DL","IN","Delhi","Union Territory","DL"),
    ("IN-GA","IN","Goa","State","GA"),("IN-GJ","IN","Gujarat","State","GJ"),
    ("IN-HR","IN","Haryana","State","HR"),("IN-HP","IN","Himachal Pradesh","State","HP"),
    ("IN-JK","IN","Jammu and Kashmir","Union Territory","JK"),("IN-JH","IN","Jharkhand","State","JH"),
    ("IN-KA","IN","Karnataka","State","KA"),("IN-KL","IN","Kerala","State","KL"),
    ("IN-LA","IN","Ladakh","Union Territory","LA"),("IN-LD","IN","Lakshadweep","Union Territory","LD"),
    ("IN-MP","IN","Madhya Pradesh","State","MP"),("IN-MH","IN","Maharashtra","State","MH"),
    ("IN-MN","IN","Manipur","State","MN"),("IN-ML","IN","Meghalaya","State","ML"),
    ("IN-MZ","IN","Mizoram","State","MZ"),("IN-NL","IN","Nagaland","State","NL"),
    ("IN-OR","IN","Odisha","State","OR"),("IN-PB","IN","Punjab","State","PB"),
    ("IN-PY","IN","Puducherry","Union Territory","PY"),("IN-RJ","IN","Rajasthan","State","RJ"),
    ("IN-SK","IN","Sikkim","State","SK"),("IN-TN","IN","Tamil Nadu","State","TN"),
    ("IN-TG","IN","Telangana","State","TG"),("IN-TR","IN","Tripura","State","TR"),
    ("IN-UP","IN","Uttar Pradesh","State","UP"),("IN-UK","IN","Uttarakhand","State","UK"),
    ("IN-WB","IN","West Bengal","State","WB"),("IN-DN","IN","Dadra and Nagar Haveli and Daman and Diu","Union Territory","DN"),
    # United Kingdom (4 constituent countries)
    ("GB-ENG","GB","England","Country","ENG"),("GB-NIR","GB","Northern Ireland","Province","NIR"),
    ("GB-SCT","GB","Scotland","Country","SCT"),("GB-WLS","GB","Wales","Country","WLS"),
    # Germany (16 Bundeslander)
    ("DE-BW","DE","Baden-Wurttemberg","Land","BW"),("DE-BY","DE","Bavaria","Land","BY"),
    ("DE-BE","DE","Berlin","Land","BE"),("DE-BB","DE","Brandenburg","Land","BB"),
    ("DE-HB","DE","Bremen","Land","HB"),("DE-HH","DE","Hamburg","Land","HH"),
    ("DE-HE","DE","Hesse","Land","HE"),("DE-MV","DE","Mecklenburg-Vorpommern","Land","MV"),
    ("DE-NI","DE","Lower Saxony","Land","NI"),("DE-NW","DE","North Rhine-Westphalia","Land","NW"),
    ("DE-RP","DE","Rhineland-Palatinate","Land","RP"),("DE-SL","DE","Saarland","Land","SL"),
    ("DE-SN","DE","Saxony","Land","SN"),("DE-ST","DE","Saxony-Anhalt","Land","ST"),
    ("DE-SH","DE","Schleswig-Holstein","Land","SH"),("DE-TH","DE","Thuringia","Land","TH"),
    # UAE (7 Emirates)
    ("AE-AZ","AE","Abu Dhabi","Emirate","AZ"),("AE-AJ","AE","Ajman","Emirate","AJ"),
    ("AE-DU","AE","Dubai","Emirate","DU"),("AE-FU","AE","Fujairah","Emirate","FU"),
    ("AE-RK","AE","Ras al-Khaimah","Emirate","RK"),("AE-SH","AE","Sharjah","Emirate","SH"),
    ("AE-UQ","AE","Umm al-Quwain","Emirate","UQ"),
    # Saudi Arabia (13 Regions)
    ("SA-01","SA","Riyadh","Region","01"),("SA-02","SA","Makkah","Region","02"),
    ("SA-03","SA","Madinah","Region","03"),("SA-04","SA","Eastern Province","Region","04"),
    ("SA-05","SA","Al-Qassim","Region","05"),("SA-06","SA","Ha'il","Region","06"),
    ("SA-07","SA","Tabuk","Region","07"),("SA-08","SA","Northern Borders","Region","08"),
    ("SA-09","SA","Jazan","Region","09"),("SA-10","SA","Najran","Region","10"),
    ("SA-11","SA","Al-Bahah","Region","11"),("SA-12","SA","Al-Jawf","Region","12"),
    ("SA-14","SA","Asir","Region","14"),
    # Mexico (32 states)
    ("MX-AGU","MX","Aguascalientes","State","AGU"),("MX-BCN","MX","Baja California","State","BCN"),
    ("MX-BCS","MX","Baja California Sur","State","BCS"),("MX-CAM","MX","Campeche","State","CAM"),
    ("MX-CHP","MX","Chiapas","State","CHP"),("MX-CHH","MX","Chihuahua","State","CHH"),
    ("MX-COA","MX","Coahuila","State","COA"),("MX-COL","MX","Colima","State","COL"),
    ("MX-DUR","MX","Durango","State","DUR"),("MX-GUA","MX","Guanajuato","State","GUA"),
    ("MX-GRO","MX","Guerrero","State","GRO"),("MX-HID","MX","Hidalgo","State","HID"),
    ("MX-JAL","MX","Jalisco","State","JAL"),("MX-MEX","MX","Mexico State","State","MEX"),
    ("MX-CMX","MX","Mexico City","Federal District","CMX"),("MX-MIC","MX","Michoacan","State","MIC"),
    ("MX-MOR","MX","Morelos","State","MOR"),("MX-NAY","MX","Nayarit","State","NAY"),
    ("MX-NLE","MX","Nuevo Leon","State","NLE"),("MX-OAX","MX","Oaxaca","State","OAX"),
    ("MX-PUE","MX","Puebla","State","PUE"),("MX-QUE","MX","Queretaro","State","QUE"),
    ("MX-ROO","MX","Quintana Roo","State","ROO"),("MX-SLP","MX","San Luis Potosi","State","SLP"),
    ("MX-SIN","MX","Sinaloa","State","SIN"),("MX-SON","MX","Sonora","State","SON"),
    ("MX-TAB","MX","Tabasco","State","TAB"),("MX-TAM","MX","Tamaulipas","State","TAM"),
    ("MX-TLA","MX","Tlaxcala","State","TLA"),("MX-VER","MX","Veracruz","State","VER"),
    ("MX-YUC","MX","Yucatan","State","YUC"),("MX-ZAC","MX","Zacatecas","State","ZAC"),
    # Brazil (26 states + 1 federal district)
    ("BR-AC","BR","Acre","State","AC"),("BR-AL","BR","Alagoas","State","AL"),
    ("BR-AP","BR","Amapa","State","AP"),("BR-AM","BR","Amazonas","State","AM"),
    ("BR-BA","BR","Bahia","State","BA"),("BR-CE","BR","Ceara","State","CE"),
    ("BR-DF","BR","Distrito Federal","Federal District","DF"),("BR-ES","BR","Espirito Santo","State","ES"),
    ("BR-GO","BR","Goias","State","GO"),("BR-MA","BR","Maranhao","State","MA"),
    ("BR-MT","BR","Mato Grosso","State","MT"),("BR-MS","BR","Mato Grosso do Sul","State","MS"),
    ("BR-MG","BR","Minas Gerais","State","MG"),("BR-PA","BR","Para","State","PA"),
    ("BR-PB","BR","Paraiba","State","PB"),("BR-PR","BR","Parana","State","PR"),
    ("BR-PE","BR","Pernambuco","State","PE"),("BR-PI","BR","Piaui","State","PI"),
    ("BR-RJ","BR","Rio de Janeiro","State","RJ"),("BR-RN","BR","Rio Grande do Norte","State","RN"),
    ("BR-RS","BR","Rio Grande do Sul","State","RS"),("BR-RO","BR","Rondonia","State","RO"),
    ("BR-RR","BR","Roraima","State","RR"),("BR-SC","BR","Santa Catarina","State","SC"),
    ("BR-SP","BR","Sao Paulo","State","SP"),("BR-SE","BR","Sergipe","State","SE"),
    ("BR-TO","BR","Tocantins","State","TO"),
    # Japan (47 Prefectures — key ones for Oracle Fusion)
    ("JP-01","JP","Hokkaido","Prefecture","01"),("JP-13","JP","Tokyo","Metropolis","13"),
    ("JP-14","JP","Kanagawa","Prefecture","14"),("JP-23","JP","Aichi","Prefecture","23"),
    ("JP-27","JP","Osaka","Prefecture","27"),("JP-26","JP","Kyoto","Prefecture","26"),
    ("JP-28","JP","Hyogo","Prefecture","28"),("JP-40","JP","Fukuoka","Prefecture","40"),
    ("JP-11","JP","Saitama","Prefecture","11"),("JP-12","JP","Chiba","Prefecture","12"),
    # France (13 metropolitan regions)
    ("FR-ARA","FR","Auvergne-Rhone-Alpes","Region","ARA"),("FR-BFC","FR","Bourgogne-Franche-Comte","Region","BFC"),
    ("FR-BRE","FR","Bretagne","Region","BRE"),("FR-CVL","FR","Centre-Val de Loire","Region","CVL"),
    ("FR-COR","FR","Corse","Region","COR"),("FR-GES","FR","Grand Est","Region","GES"),
    ("FR-HDF","FR","Hauts-de-France","Region","HDF"),("FR-IDF","FR","Ile-de-France","Region","IDF"),
    ("FR-NOR","FR","Normandie","Region","NOR"),("FR-NAQ","FR","Nouvelle-Aquitaine","Region","NAQ"),
    ("FR-OCC","FR","Occitanie","Region","OCC"),("FR-PDL","FR","Pays de la Loire","Region","PDL"),
    ("FR-PAC","FR","Provence-Alpes-Cote d'Azur","Region","PAC"),
]
# fmt: on

# ═══════════════════════════════════════════════════════════════════════════
# SHEET 3: ISO 4217 CURRENCIES
# ═══════════════════════════════════════════════════════════════════════════

CURRENCY_HEADERS = [
    "CURRENCY_CODE",     # ISO 4217 alpha-3
    "NUMERIC_CODE",      # ISO 4217 numeric
    "CURRENCY_NAME",     # Full name
    "MINOR_UNIT",        # Decimal places (0, 2, 3)
    "SYMBOL",            # Common symbol
    "USED_BY_COUNTRIES", # Comma-separated alpha-2 codes
]
CURRENCY_WIDTHS = [16, 14, 35, 12, 10, 60]

# fmt: off
CURRENCIES = [
    ("AED","784","UAE Dirham","2","د.إ","AE"),
    ("AFN","971","Afghan Afghani","2","؋","AF"),
    ("ALL","008","Albanian Lek","2","L","AL"),
    ("AMD","051","Armenian Dram","2","֏","AM"),
    ("ANG","532","Netherlands Antillean Guilder","2","ƒ","CW,SX"),
    ("AOA","973","Angolan Kwanza","2","Kz","AO"),
    ("ARS","032","Argentine Peso","2","$","AR"),
    ("AUD","036","Australian Dollar","2","A$","AU,KI,NR,TV"),
    ("AWG","533","Aruban Florin","2","ƒ","AW"),
    ("AZN","944","Azerbaijani Manat","2","₼","AZ"),
    ("BAM","977","Convertible Mark","2","KM","BA"),
    ("BBD","052","Barbadian Dollar","2","Bds$","BB"),
    ("BDT","050","Bangladeshi Taka","2","৳","BD"),
    ("BGN","975","Bulgarian Lev","2","лв","BG"),
    ("BHD","048","Bahraini Dinar","3","BD","BH"),
    ("BIF","108","Burundian Franc","0","FBu","BI"),
    ("BMD","060","Bermudian Dollar","2","$","BM"),
    ("BND","096","Brunei Dollar","2","B$","BN"),
    ("BOB","068","Bolivian Boliviano","2","Bs","BO"),
    ("BRL","986","Brazilian Real","2","R$","BR"),
    ("BSD","044","Bahamian Dollar","2","B$","BS"),
    ("BTN","064","Bhutanese Ngultrum","2","Nu","BT"),
    ("BWP","072","Botswana Pula","2","P","BW"),
    ("BYN","933","Belarusian Ruble","2","Br","BY"),
    ("BZD","084","Belize Dollar","2","BZ$","BZ"),
    ("CAD","124","Canadian Dollar","2","C$","CA"),
    ("CDF","976","Congolese Franc","2","FC","CD"),
    ("CHF","756","Swiss Franc","2","CHF","CH,LI"),
    ("CLP","152","Chilean Peso","0","$","CL"),
    ("CNY","156","Chinese Yuan","2","¥","CN"),
    ("COP","170","Colombian Peso","2","$","CO"),
    ("CRC","188","Costa Rican Colon","2","₡","CR"),
    ("CUP","192","Cuban Peso","2","₱","CU"),
    ("CVE","132","Cape Verdean Escudo","2","$","CV"),
    ("CZK","203","Czech Koruna","2","Kč","CZ"),
    ("DJF","262","Djiboutian Franc","0","Fdj","DJ"),
    ("DKK","208","Danish Krone","2","kr","DK,FO,GL"),
    ("DOP","214","Dominican Peso","2","RD$","DO"),
    ("DZD","012","Algerian Dinar","2","د.ج","DZ"),
    ("EGP","818","Egyptian Pound","2","E£","EG"),
    ("ERN","232","Eritrean Nakfa","2","Nfk","ER"),
    ("ETB","230","Ethiopian Birr","2","Br","ET"),
    ("EUR","978","Euro","2","€","AT,BE,CY,EE,FI,FR,DE,GR,IE,IT,LV,LT,LU,MT,NL,PT,SK,SI,ES,HR,AD,MC,SM,VA,ME,XK"),
    ("FJD","242","Fijian Dollar","2","FJ$","FJ"),
    ("FKP","238","Falkland Islands Pound","2","£","FK"),
    ("GBP","826","Pound Sterling","2","£","GB,IM,JE,GG"),
    ("GEL","981","Georgian Lari","2","₾","GE"),
    ("GHS","936","Ghanaian Cedi","2","GH₵","GH"),
    ("GIP","292","Gibraltar Pound","2","£","GI"),
    ("GMD","270","Gambian Dalasi","2","D","GM"),
    ("GNF","324","Guinean Franc","0","FG","GN"),
    ("GTQ","320","Guatemalan Quetzal","2","Q","GT"),
    ("GYD","328","Guyanese Dollar","2","G$","GY"),
    ("HKD","344","Hong Kong Dollar","2","HK$","HK"),
    ("HNL","340","Honduran Lempira","2","L","HN"),
    ("HTG","332","Haitian Gourde","2","G","HT"),
    ("HUF","348","Hungarian Forint","2","Ft","HU"),
    ("IDR","360","Indonesian Rupiah","2","Rp","ID"),
    ("ILS","376","Israeli New Shekel","2","₪","IL,PS"),
    ("INR","356","Indian Rupee","2","₹","IN"),
    ("IQD","368","Iraqi Dinar","3","ع.د","IQ"),
    ("IRR","364","Iranian Rial","2","﷼","IR"),
    ("ISK","352","Icelandic Krona","0","kr","IS"),
    ("JMD","388","Jamaican Dollar","2","J$","JM"),
    ("JOD","400","Jordanian Dinar","3","JD","JO"),
    ("JPY","392","Japanese Yen","0","¥","JP"),
    ("KES","404","Kenyan Shilling","2","KSh","KE"),
    ("KGS","417","Kyrgyzstani Som","2","сом","KG"),
    ("KHR","116","Cambodian Riel","2","៛","KH"),
    ("KMF","174","Comorian Franc","0","CF","KM"),
    ("KPW","408","North Korean Won","2","₩","KP"),
    ("KRW","410","South Korean Won","0","₩","KR"),
    ("KWD","414","Kuwaiti Dinar","3","د.ك","KW"),
    ("KYD","136","Cayman Islands Dollar","2","CI$","KY"),
    ("KZT","398","Kazakhstani Tenge","2","₸","KZ"),
    ("LAK","418","Lao Kip","2","₭","LA"),
    ("LBP","422","Lebanese Pound","2","ل.ل","LB"),
    ("LKR","144","Sri Lankan Rupee","2","Rs","LK"),
    ("LRD","430","Liberian Dollar","2","L$","LR"),
    ("LSL","426","Lesotho Loti","2","L","LS"),
    ("LYD","434","Libyan Dinar","3","ل.د","LY"),
    ("MAD","504","Moroccan Dirham","2","د.م.","MA"),
    ("MDL","498","Moldovan Leu","2","L","MD"),
    ("MGA","969","Malagasy Ariary","2","Ar","MG"),
    ("MKD","807","Macedonian Denar","2","ден","MK"),
    ("MMK","104","Myanmar Kyat","2","K","MM"),
    ("MNT","496","Mongolian Tugrik","2","₮","MN"),
    ("MOP","446","Macanese Pataca","2","MOP$","MO"),
    ("MRU","929","Mauritanian Ouguiya","2","UM","MR"),
    ("MUR","480","Mauritian Rupee","2","Rs","MU"),
    ("MVR","462","Maldivian Rufiyaa","2","Rf","MV"),
    ("MWK","454","Malawian Kwacha","2","MK","MW"),
    ("MXN","484","Mexican Peso","2","Mex$","MX"),
    ("MYR","458","Malaysian Ringgit","2","RM","MY"),
    ("MZN","943","Mozambican Metical","2","MT","MZ"),
    ("NAD","516","Namibian Dollar","2","N$","NA"),
    ("NGN","566","Nigerian Naira","2","₦","NG"),
    ("NIO","558","Nicaraguan Cordoba","2","C$","NI"),
    ("NOK","578","Norwegian Krone","2","kr","NO"),
    ("NPR","524","Nepalese Rupee","2","Rs","NP"),
    ("NZD","554","New Zealand Dollar","2","NZ$","NZ"),
    ("OMR","512","Omani Rial","3","ر.ع.","OM"),
    ("PAB","590","Panamanian Balboa","2","B/.","PA"),
    ("PEN","604","Peruvian Sol","2","S/.","PE"),
    ("PGK","598","Papua New Guinean Kina","2","K","PG"),
    ("PHP","608","Philippine Peso","2","₱","PH"),
    ("PKR","586","Pakistani Rupee","2","Rs","PK"),
    ("PLN","985","Polish Zloty","2","zł","PL"),
    ("PYG","600","Paraguayan Guarani","0","₲","PY"),
    ("QAR","634","Qatari Riyal","2","ر.ق","QA"),
    ("RON","946","Romanian Leu","2","lei","RO"),
    ("RSD","941","Serbian Dinar","2","din","RS"),
    ("RUB","643","Russian Ruble","2","₽","RU"),
    ("RWF","646","Rwandan Franc","0","RF","RW"),
    ("SAR","682","Saudi Riyal","2","ر.س","SA"),
    ("SBD","090","Solomon Islands Dollar","2","SI$","SB"),
    ("SCR","690","Seychellois Rupee","2","Rs","SC"),
    ("SDG","938","Sudanese Pound","2","ج.س","SD"),
    ("SEK","752","Swedish Krona","2","kr","SE"),
    ("SGD","702","Singapore Dollar","2","S$","SG"),
    ("SLE","925","Sierra Leonean Leone","2","Le","SL"),
    ("SOS","706","Somali Shilling","2","Sh","SO"),
    ("SRD","968","Surinamese Dollar","2","$","SR"),
    ("SSP","728","South Sudanese Pound","2","£","SS"),
    ("STN","930","Sao Tomean Dobra","2","Db","ST"),
    ("SYP","760","Syrian Pound","2","£S","SY"),
    ("SZL","748","Swazi Lilangeni","2","E","SZ"),
    ("THB","764","Thai Baht","2","฿","TH"),
    ("TJS","972","Tajikistani Somoni","2","SM","TJ"),
    ("TMT","934","Turkmenistani Manat","2","T","TM"),
    ("TND","788","Tunisian Dinar","3","د.ت","TN"),
    ("TOP","776","Tongan Pa'anga","2","T$","TO"),
    ("TRY","949","Turkish Lira","2","₺","TR"),
    ("TTD","780","Trinidad and Tobago Dollar","2","TT$","TT"),
    ("TWD","901","New Taiwan Dollar","2","NT$","TW"),
    ("TZS","834","Tanzanian Shilling","2","TSh","TZ"),
    ("UAH","980","Ukrainian Hryvnia","2","₴","UA"),
    ("UGX","800","Ugandan Shilling","0","USh","UG"),
    ("USD","840","US Dollar","2","$","US,AS,EC,SV,GU,MH,FM,MP,PW,PA,PR,TL,VI"),
    ("UYU","858","Uruguayan Peso","2","$U","UY"),
    ("UZS","860","Uzbekistani Som","2","сўм","UZ"),
    ("VES","928","Venezuelan Bolivar","2","Bs.S","VE"),
    ("VND","704","Vietnamese Dong","0","₫","VN"),
    ("VUV","548","Vanuatu Vatu","0","VT","VU"),
    ("WST","882","Samoan Tala","2","WS$","WS"),
    ("XAF","950","Central African CFA Franc","0","FCFA","CM,CF,TD,CG,GQ,GA"),
    ("XCD","951","East Caribbean Dollar","2","EC$","AG,DM,GD,KN,LC,VC"),
    ("XOF","952","West African CFA Franc","0","CFA","BJ,BF,CI,GW,ML,NE,SN,TG"),
    ("XPF","953","CFP Franc","0","F","PF,NC,WF"),
    ("YER","886","Yemeni Rial","2","﷼","YE"),
    ("ZAR","710","South African Rand","2","R","ZA"),
    ("ZMW","967","Zambian Kwacha","2","ZK","ZM"),
    ("ZWL","932","Zimbabwean Dollar","2","Z$","ZW"),
]
# fmt: on

# ═══════════════════════════════════════════════════════════════════════════
# SHEET 4: ISO 639-1 LANGUAGES
# ═══════════════════════════════════════════════════════════════════════════

LANGUAGE_HEADERS = [
    "LANGUAGE_CODE",     # ISO 639-1 (2-letter)
    "LANGUAGE_CODE_3",   # ISO 639-2/T (3-letter)
    "LANGUAGE_NAME",     # English name
    "NATIVE_NAME",       # Endonym
    "SCRIPT_DIRECTION",  # LTR or RTL
    "USED_BY_COUNTRIES", # Major countries (alpha-2)
]
LANGUAGE_WIDTHS = [16, 18, 30, 30, 16, 50]

# fmt: off
LANGUAGES = [
    ("af","afr","Afrikaans","Afrikaans","LTR","ZA,NA"),
    ("am","amh","Amharic","አማርኛ","LTR","ET"),
    ("ar","ara","Arabic","العربية","RTL","SA,AE,EG,IQ,JO,KW,LB,LY,MA,OM,QA,SD,SY,TN,YE,BH,DZ"),
    ("az","aze","Azerbaijani","Azərbaycanca","LTR","AZ"),
    ("be","bel","Belarusian","Беларуская","LTR","BY"),
    ("bg","bul","Bulgarian","Български","LTR","BG"),
    ("bn","ben","Bengali","বাংলা","LTR","BD,IN"),
    ("bs","bos","Bosnian","Bosanski","LTR","BA"),
    ("ca","cat","Catalan","Català","LTR","AD,ES"),
    ("cs","ces","Czech","Čeština","LTR","CZ"),
    ("da","dan","Danish","Dansk","LTR","DK"),
    ("de","deu","German","Deutsch","LTR","DE,AT,CH,LI,LU,BE"),
    ("dv","div","Divehi","ދިވެހި","RTL","MV"),
    ("dz","dzo","Dzongkha","རྫོང་ཁ","LTR","BT"),
    ("el","ell","Greek","Ελληνικά","LTR","GR,CY"),
    ("en","eng","English","English","LTR","US,GB,AU,CA,NZ,IE,SG,IN,ZA,NG,KE,GH,PH"),
    ("es","spa","Spanish","Español","LTR","ES,MX,AR,CO,PE,VE,CL,EC,GT,CU,BO,DO,HN,PY,SV,NI,CR,PA,UY"),
    ("et","est","Estonian","Eesti","LTR","EE"),
    ("fa","fas","Persian","فارسی","RTL","IR,AF"),
    ("fi","fin","Finnish","Suomi","LTR","FI"),
    ("fr","fra","French","Français","LTR","FR,BE,CH,CA,LU,MC,SN,CI,CM,CD,MG,ML,BF,NE,TD,GN,BJ,TG,GA,DJ,CF"),
    ("he","heb","Hebrew","עברית","RTL","IL"),
    ("hi","hin","Hindi","हिन्दी","LTR","IN"),
    ("hr","hrv","Croatian","Hrvatski","LTR","HR,BA"),
    ("hu","hun","Hungarian","Magyar","LTR","HU"),
    ("hy","hye","Armenian","Հայերեն","LTR","AM"),
    ("id","ind","Indonesian","Bahasa Indonesia","LTR","ID"),
    ("is","isl","Icelandic","Íslenska","LTR","IS"),
    ("it","ita","Italian","Italiano","LTR","IT,CH,SM,VA"),
    ("ja","jpn","Japanese","日本語","LTR","JP"),
    ("ka","kat","Georgian","ქართული","LTR","GE"),
    ("kk","kaz","Kazakh","Қазақша","LTR","KZ"),
    ("km","khm","Khmer","ខ្មែរ","LTR","KH"),
    ("ko","kor","Korean","한국어","LTR","KR,KP"),
    ("ky","kir","Kyrgyz","Кыргызча","LTR","KG"),
    ("lo","lao","Lao","ລາວ","LTR","LA"),
    ("lt","lit","Lithuanian","Lietuvių","LTR","LT"),
    ("lv","lav","Latvian","Latviešu","LTR","LV"),
    ("mg","mlg","Malagasy","Malagasy","LTR","MG"),
    ("mk","mkd","Macedonian","Македонски","LTR","MK"),
    ("mn","mon","Mongolian","Монгол","LTR","MN"),
    ("ms","msa","Malay","Bahasa Melayu","LTR","MY,BN,SG"),
    ("mt","mlt","Maltese","Malti","LTR","MT"),
    ("my","mya","Burmese","မြန်မာဘာသာ","LTR","MM"),
    ("ne","nep","Nepali","नेपाली","LTR","NP"),
    ("nl","nld","Dutch","Nederlands","LTR","NL,BE,SR"),
    ("no","nor","Norwegian","Norsk","LTR","NO"),
    ("pl","pol","Polish","Polski","LTR","PL"),
    ("ps","pus","Pashto","پښتو","RTL","AF"),
    ("pt","por","Portuguese","Português","LTR","PT,BR,AO,MZ,GW,CV,ST,TL"),
    ("ro","ron","Romanian","Română","LTR","RO,MD"),
    ("ru","rus","Russian","Русский","LTR","RU,BY,KZ,KG"),
    ("rw","kin","Kinyarwanda","Ikinyarwanda","LTR","RW"),
    ("si","sin","Sinhala","සිංහල","LTR","LK"),
    ("sk","slk","Slovak","Slovenčina","LTR","SK"),
    ("sl","slv","Slovenian","Slovenščina","LTR","SI"),
    ("sm","smo","Samoan","Gagana Samoa","LTR","WS"),
    ("so","som","Somali","Soomaali","LTR","SO"),
    ("sq","sqi","Albanian","Shqip","LTR","AL,XK"),
    ("sr","srp","Serbian","Српски","LTR","RS,BA,ME"),
    ("sv","swe","Swedish","Svenska","LTR","SE,FI"),
    ("sw","swa","Swahili","Kiswahili","LTR","KE,TZ,UG"),
    ("ta","tam","Tamil","தமிழ்","LTR","IN,LK,SG"),
    ("te","tel","Telugu","తెలుగు","LTR","IN"),
    ("tg","tgk","Tajik","Тоҷикӣ","LTR","TJ"),
    ("th","tha","Thai","ไทย","LTR","TH"),
    ("ti","tir","Tigrinya","ትግርኛ","LTR","ER,ET"),
    ("tk","tuk","Turkmen","Türkmen","LTR","TM"),
    ("tl","tgl","Tagalog","Tagalog","LTR","PH"),
    ("tr","tur","Turkish","Türkçe","LTR","TR,CY"),
    ("uk","ukr","Ukrainian","Українська","LTR","UA"),
    ("ur","urd","Urdu","اردو","RTL","PK,IN"),
    ("uz","uzb","Uzbek","Oʻzbek","LTR","UZ"),
    ("vi","vie","Vietnamese","Tiếng Việt","LTR","VN"),
    ("zh","zho","Chinese","中文","LTR","CN,TW,HK,MO,SG"),
    ("zu","zul","Zulu","isiZulu","LTR","ZA"),
]
# fmt: on


# ═══════════════════════════════════════════════════════════════════════════
# SHEET 5: PHONE NUMBER FORMATS (ITU-T E.164)
# Country-specific phone number formats for data validation & conversion
# ═══════════════════════════════════════════════════════════════════════════

PHONE_HEADERS = [
    "COUNTRY_CODE_A2",       # ISO 3166-1 alpha-2 (cross-ref Sheet 1)
    "COUNTRY_NAME",          # Country name
    "DIALING_CODE",          # ITU-T E.164 country code
    "PHONE_FORMAT",          # Display format (X = digit)
    "PHONE_REGEX",           # Regex pattern for validation
    "MOBILE_FORMAT",         # Mobile number format
    "MOBILE_REGEX",          # Mobile validation regex
    "LANDLINE_FORMAT",       # Landline format
    "TOTAL_DIGITS",          # Total digits (excl. country code)
    "TRUNK_PREFIX",          # National trunk prefix (0 or 1)
    "EXAMPLE_MOBILE",        # Sample mobile number
    "EXAMPLE_LANDLINE",      # Sample landline number
    "NOTES",                 # ERP migration notes
]
PHONE_WIDTHS = [18, 30, 14, 28, 35, 28, 35, 28, 14, 14, 22, 22, 40]

# fmt: off
# (a2, name, dial, phone_fmt, phone_regex, mobile_fmt, mobile_regex, landline_fmt, digits, trunk, ex_mobile, ex_land, notes)
PHONE_FORMATS = [
    ("US","United States","+1","(XXX) XXX-XXXX",r"^\+1[2-9]\d{9}$","(XXX) XXX-XXXX",r"^\+1[2-9]\d{2}[2-9]\d{6}$","(XXX) XXX-XXXX","10","1","+1 (212) 555-1234","+1 (212) 555-1234","NANP; area code required; no trunk prefix"),
    ("GB","United Kingdom","+44","0XXXX XXXXXX",r"^\+44[1-9]\d{9,10}$","07XXX XXXXXX",r"^\+447\d{9}$","0XXXX XXXXXX","10-11","0","+44 7700 900123","+44 20 7946 0958","Drop leading 0 for international; London 020, mobile 07"),
    ("IN","India","+91","XXXXX XXXXX",r"^\+91[6-9]\d{9}$","XXXXX XXXXX",r"^\+91[6-9]\d{9}$","0XX-XXXXXXXX","10","0","+91 98765 43210","+91 11 2345 6789","10-digit all numbers; mobile starts 6-9; landline has STD code"),
    ("DE","Germany","+49","0XXX XXXXXXX",r"^\+49\d{10,11}$","01XX XXXXXXXX",r"^\+491[5-7]\d{8,9}$","0XXX XXXXXXX","10-11","0","+49 151 12345678","+49 30 12345678","Variable length; mobile 015x/016x/017x"),
    ("FR","France","+33","0X XX XX XX XX",r"^\+33[1-9]\d{8}$","06 XX XX XX XX",r"^\+33[67]\d{8}$","0X XX XX XX XX","9","0","+33 6 12 34 56 78","+33 1 23 45 67 89","9 digits after country code; mobile 06/07"),
    ("AU","Australia","+61","0X XXXX XXXX",r"^\+61[2-9]\d{8}$","04XX XXX XXX",r"^\+614\d{8}$","0X XXXX XXXX","9","0","+61 412 345 678","+61 2 1234 5678","9 digits; mobile starts 04; landline area codes 02-08"),
    ("CA","Canada","+1","(XXX) XXX-XXXX",r"^\+1[2-9]\d{9}$","(XXX) XXX-XXXX",r"^\+1[2-9]\d{2}[2-9]\d{6}$","(XXX) XXX-XXXX","10","1","+1 (416) 555-1234","+1 (416) 555-1234","NANP shared with US; 10-digit dialing"),
    ("JP","Japan","+81","0XX-XXXX-XXXX",r"^\+81\d{9,10}$","090-XXXX-XXXX",r"^\+81[789]0\d{8}$","0XX-XXXX-XXXX","9-10","0","+81 90 1234 5678","+81 3 1234 5678","Variable; mobile 070/080/090; Tokyo area 03"),
    ("CN","China","+86","XXX XXXX XXXX",r"^\+86\d{11}$","1XX XXXX XXXX",r"^\+861[3-9]\d{9}$","0XX XXXX XXXX","11","0","+86 138 1234 5678","+86 10 1234 5678","11 digits; mobile starts 13x-19x"),
    ("BR","Brazil","+55","(XX) XXXXX-XXXX",r"^\+55\d{10,11}$","(XX) 9XXXX-XXXX",r"^\+55\d{2}9\d{8}$","(XX) XXXX-XXXX","10-11","0","+55 11 91234 5678","+55 11 1234 5678","Mobile 11 digits (9 prefix); landline 10"),
    ("MX","Mexico","+52","XX XXXX XXXX",r"^\+52\d{10}$","XX XXXX XXXX",r"^\+52\d{10}$","XX XXXX XXXX","10","","+52 55 1234 5678","+52 55 1234 5678","10 digits; no mobile/landline distinction since 2019"),
    ("SA","Saudi Arabia","+966","0XX XXX XXXX",r"^\+966[1-9]\d{8}$","05X XXX XXXX",r"^\+9665\d{8}$","0XX XXX XXXX","9","0","+966 50 123 4567","+966 11 123 4567","9 digits; mobile 05x; Riyadh 011"),
    ("AE","United Arab Emirates","+971","0XX XXX XXXX",r"^\+971[2-9]\d{7,8}$","05X XXX XXXX",r"^\+9715[024568]\d{7}$","0X XXX XXXX","8-9","0","+971 50 123 4567","+971 2 123 4567","Mobile 05x (9 digits); landline 02-09 (8 digits)"),
    ("SG","Singapore","+65","XXXX XXXX",r"^\+65[3689]\d{7}$","9XXX XXXX",r"^\+65[89]\d{7}$","6XXX XXXX","8","","+65 9123 4567","+65 6123 4567","8 digits; no trunk prefix; mobile 8/9"),
    ("ZA","South Africa","+27","0XX XXX XXXX",r"^\+27\d{9}$","0XX XXX XXXX",r"^\+27[6-8]\d{8}$","0XX XXX XXXX","9","0","+27 82 123 4567","+27 11 123 4567","9 digits; mobile 06x/07x/08x"),
    ("NG","Nigeria","+234","0XXX XXX XXXX",r"^\+234[1-9]\d{9}$","0XXX XXX XXXX",r"^\+234[7-9]0\d{8}$","0XX XXX XXXX","10","0","+234 803 123 4567","+234 1 123 4567","10 digits; mobile 070x-090x"),
    ("KR","South Korea","+82","0XX-XXXX-XXXX",r"^\+82\d{9,10}$","01X-XXXX-XXXX",r"^\+821[016-9]\d{7,8}$","0XX-XXXX-XXXX","9-10","0","+82 10 1234 5678","+82 2 1234 5678","Mobile 010; Seoul 02"),
    ("IT","Italy","+39","0XX XXXX XXXX",r"^\+39\d{9,11}$","3XX XXX XXXX",r"^\+393\d{8,9}$","0XX XXXX XXXX","9-11","","+39 312 345 6789","+39 02 1234 5678","No trunk prefix for international; mobile 3xx"),
    ("ES","Spain","+34","XXX XXX XXX",r"^\+34[6-9]\d{8}$","6XX XXX XXX",r"^\+34[67]\d{8}$","9XX XXX XXX","9","","+34 612 345 678","+34 912 345 678","9 digits; mobile 6xx/7xx; landline 9xx"),
    ("NL","Netherlands","+31","0XX XXX XXXX",r"^\+31\d{9}$","06 XXXXXXXX",r"^\+316\d{8}$","0XX XXX XXXX","9","0","+31 6 12345678","+31 20 1234567","9 digits; mobile 06"),
    ("SE","Sweden","+46","0XX-XXX XX XX",r"^\+46\d{7,9}$","07X-XXX XX XX",r"^\+467\d{8}$","0XX-XXX XX XX","7-9","0","+46 70 123 45 67","+46 8 123 456","Variable length; mobile 07x"),
    ("CH","Switzerland","+41","0XX XXX XX XX",r"^\+41\d{9}$","07X XXX XX XX",r"^\+417[5-9]\d{7}$","0XX XXX XX XX","9","0","+41 78 123 45 67","+41 44 123 45 67","9 digits; mobile 075-079"),
    ("PL","Poland","+48","XXX XXX XXX",r"^\+48\d{9}$","XXX XXX XXX",r"^\+48[5-8]\d{8}$","XX XXX XXXX","9","","+48 512 345 678","+48 22 123 4567","9 digits; no trunk prefix for intl"),
    ("RU","Russia","+7","(XXX) XXX-XX-XX",r"^\+7\d{10}$","(9XX) XXX-XX-XX",r"^\+79\d{9}$","(XXX) XXX-XX-XX","10","8","+7 916 123 45 67","+7 495 123 45 67","10 digits; mobile 9xx; trunk 8 for domestic"),
    ("TR","Turkey","+90","0XXX XXX XX XX",r"^\+90\d{10}$","05XX XXX XX XX",r"^\+905\d{9}$","0XXX XXX XX XX","10","0","+90 532 123 45 67","+90 212 123 45 67","10 digits; mobile 05xx"),
    ("PH","Philippines","+63","0XXX XXX XXXX",r"^\+63\d{10}$","09XX XXX XXXX",r"^\+639\d{9}$","0XX XXX XXXX","10","0","+63 917 123 4567","+63 2 8123 4567","10 digits; mobile 09xx"),
    ("ID","Indonesia","+62","0XXX-XXXX-XXXX",r"^\+62\d{9,12}$","08XX-XXXX-XXXX",r"^\+628\d{8,11}$","0XX-XXXXXXX","9-12","0","+62 812 3456 7890","+62 21 123 4567","Variable; mobile 08xx"),
    ("TH","Thailand","+66","0XX XXX XXXX",r"^\+66\d{8,9}$","0XX XXX XXXX",r"^\+66[689]\d{8}$","0XX XXX XXXX","8-9","0","+66 81 234 5678","+66 2 123 4567","Mobile 9 digits (06/08/09); landline 8"),
    ("MY","Malaysia","+60","0XX-XXX XXXX",r"^\+60\d{9,10}$","01X-XXX XXXX",r"^\+601[0-9]\d{7,8}$","0X-XXXX XXXX","9-10","0","+60 12 345 6789","+60 3 1234 5678","Mobile 01x; KL area 03"),
    ("PK","Pakistan","+92","0XXX-XXXXXXX",r"^\+92\d{10}$","03XX-XXXXXXX",r"^\+923\d{9}$","0XX-XXXXXXX","10","0","+92 300 1234567","+92 21 12345678","10 digits; mobile 03xx"),
    ("EG","Egypt","+20","0XX XXXX XXXX",r"^\+20\d{10}$","01X XXXX XXXX",r"^\+201[0-9]\d{8}$","0X XXXX XXXX","10","0","+20 10 1234 5678","+20 2 1234 5678","10 digits; mobile 01x"),
    ("KE","Kenya","+254","0XXX XXXXXX",r"^\+254\d{9}$","07XX XXXXXX",r"^\+2547\d{8}$","0XX XXXXXXX","9","0","+254 712 345 678","+254 20 123 4567","9 digits; mobile 07x"),
    ("BD","Bangladesh","+880","0XXXX-XXXXXX",r"^\+880\d{10}$","01XXX-XXXXXX",r"^\+8801\d{9}$","0XX-XXXXXXXX","10","0","+880 1712 345678","+880 2 1234 5678","10 digits; mobile 01xxx"),
    ("IL","Israel","+972","0XX-XXX-XXXX",r"^\+972\d{8,9}$","05X-XXX-XXXX",r"^\+9725\d{8}$","0X-XXX-XXXX","8-9","0","+972 50 123 4567","+972 2 123 4567","Mobile 05x (9 digits); landline 8 digits"),
    ("QA","Qatar","+974","XXXX XXXX",r"^\+974[3-7]\d{7}$","XXXX XXXX",r"^\+974[3567]\d{7}$","XXXX XXXX","8","","+974 3312 3456","+974 4412 3456","8 digits; no trunk prefix"),
    ("KW","Kuwait","+965","XXXX XXXX",r"^\+965\d{8}$","XXXX XXXX",r"^\+965[569]\d{7}$","XXXX XXXX","8","","+965 5123 4567","+965 2123 4567","8 digits; mobile 5x/6x/9x"),
    ("BH","Bahrain","+973","XXXX XXXX",r"^\+973\d{8}$","XXXX XXXX",r"^\+973[3]\d{7}$","XXXX XXXX","8","","+973 3612 3456","+973 1712 3456","8 digits; mobile 3xxx"),
    ("OM","Oman","+968","XXXX XXXX",r"^\+968\d{8}$","XXXX XXXX",r"^\+968[79]\d{7}$","XXXX XXXX","8","","+968 9123 4567","+968 2412 3456","8 digits; mobile 7x/9x"),
    ("JO","Jordan","+962","0X XXXX XXXX",r"^\+962\d{8,9}$","07X XXXX XXXX",r"^\+9627[789]\d{7}$","0X XXX XXXX","8-9","0","+962 79 123 4567","+962 6 123 4567","Mobile 07x (9 digits)"),
    ("NZ","New Zealand","+64","0XX XXX XXXX",r"^\+64\d{8,9}$","02X XXX XXXX",r"^\+642[0-9]\d{6,8}$","0X XXX XXXX","8-9","0","+64 21 123 4567","+64 9 123 4567","Mobile 02x; variable length"),
    ("CL","Chile","+56","X XXXX XXXX",r"^\+56\d{9}$","9 XXXX XXXX",r"^\+569\d{8}$","XX XXX XXXX","9","","+56 9 1234 5678","+56 2 1234 5678","9 digits; mobile starts 9"),
    ("CO","Colombia","+57","XXX XXX XXXX",r"^\+57\d{10}$","3XX XXX XXXX",r"^\+573\d{9}$","X XXX XXXX","10","","+57 310 123 4567","+57 1 234 5678","10 digits; mobile 3xx"),
    ("PE","Peru","+51","(XX) XXX XXXX",r"^\+51\d{9}$","9XX XXX XXX",r"^\+519\d{8}$","(XX) XXX XXXX","9","","+51 912 345 678","+51 1 234 5678","9 digits; mobile 9xx"),
    ("AR","Argentina","+54","(XX) XXXX-XXXX",r"^\+54\d{10}$","(XX) XXXX-XXXX",r"^\+54\d{10}$","(XX) XXXX-XXXX","10","0","+54 11 1234 5678","+54 11 1234 5678","10 digits; Buenos Aires 11"),
    ("KH","Cambodia","+855","0XX XXX XXXX",r"^\+855\d{8,9}$","0XX XXX XXXX",r"^\+855[1-9]\d{7,8}$","0XX XXX XXX","8-9","0","+855 12 345 678","+855 23 123 456","Mobile 8-9 digits"),
    ("VN","Viet Nam","+84","0XXX XXX XXXX",r"^\+84\d{9,10}$","0XXX XXX XXXX",r"^\+84[3-9]\d{8}$","0XX XXXX XXXX","9-10","0","+84 90 123 4567","+84 24 1234 5678","Mobile 9 or 10 digits"),
]
# fmt: on

# ═══════════════════════════════════════════════════════════════════════════
# SHEET 6: POSTAL / ZIP / PIN CODE FORMATS
# Country-specific postal code formats for address validation
# ═══════════════════════════════════════════════════════════════════════════

POSTAL_HEADERS = [
    "COUNTRY_CODE_A2",       # ISO 3166-1 alpha-2 (cross-ref Sheet 1)
    "COUNTRY_NAME",          # Country name
    "POSTAL_CODE_NAME",      # Local name (ZIP code, PIN code, Postcode, etc.)
    "FORMAT",                # Human-readable format (N=digit, A=letter, S=space)
    "REGEX",                 # Validation regex
    "LENGTH",                # Character length(s)
    "EXAMPLE",               # Example postal code
    "HAS_SUBDIVISION_PREFIX", # Y/N — first digits indicate state/region
    "ORACLE_ADDRESS_FIELD",  # Oracle Fusion field name for postal code
    "NOTES",                 # Data conversion notes
]
POSTAL_WIDTHS = [18, 30, 22, 25, 35, 10, 20, 22, 22, 50]

# fmt: off
POSTAL_CODES = [
    ("US","United States","ZIP Code","NNNNN or NNNNN-NNNN",r"^\d{5}(-\d{4})?$","5 or 10","10001","Y","POSTAL_CODE","ZIP+4 optional; first 3 digits = SCF area"),
    ("GB","United Kingdom","Postcode","AN NAA / ANN NAA / AAN NAA / AANN NAA / ANA NAA / AANA NAA",r"^[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}$","6-8","SW1A 1AA","Y","POSTAL_CODE","Outward (area+district) + Inward (sector+unit); space between"),
    ("IN","India","PIN Code","NNN NNN",r"^\d{6}$","6","110001","Y","POSTAL_CODE","6 digits; first digit = postal zone (1-8); no space in Oracle"),
    ("DE","Germany","Postleitzahl (PLZ)","NNNNN",r"^\d{5}$","5","10115","Y","POSTAL_CODE","5 digits; first 2 = routing zone"),
    ("FR","France","Code Postal","NNNNN",r"^\d{5}$","5","75001","Y","POSTAL_CODE","5 digits; first 2 = department number"),
    ("AU","Australia","Postcode","NNNN",r"^\d{4}$","4","2000","Y","POSTAL_CODE","4 digits; first digit = state (2=NSW, 3=VIC, 4=QLD, etc.)"),
    ("CA","Canada","Postal Code","ANA NAN",r"^[A-Z]\d[A-Z]\s?\d[A-Z]\d$","6-7","K1A 0B1","Y","POSTAL_CODE","Alternating letter-digit; first letter = province"),
    ("JP","Japan","Yubin Bango","NNN-NNNN",r"^\d{3}-?\d{4}$","7-8","100-0001","Y","POSTAL_CODE","7 digits with hyphen after 3rd; first 3 = region"),
    ("CN","China","Youzheng Bianma","NNNNNN",r"^\d{6}$","6","100000","Y","POSTAL_CODE","6 digits; first 2 = province"),
    ("BR","Brazil","CEP","NNNNN-NNN",r"^\d{5}-?\d{3}$","8-9","01001-000","Y","POSTAL_CODE","8 digits; hyphen after 5th; first digit = region"),
    ("MX","Mexico","Codigo Postal (CP)","NNNNN",r"^\d{5}$","5","06600","Y","POSTAL_CODE","5 digits; first 2 = state"),
    ("SA","Saudi Arabia","Postal Code","NNNNN",r"^\d{5}$","5","11564","Y","POSTAL_CODE","5 digits; 5-digit National Address system"),
    ("AE","United Arab Emirates","N/A","","","","","N","","No nationwide postal code system; use PO Box"),
    ("SG","Singapore","Postal Code","NNNNNN",r"^\d{6}$","6","238823","Y","POSTAL_CODE","6 digits; first 2 = postal sector"),
    ("ZA","South Africa","Postal Code","NNNN",r"^\d{4}$","4","0001","Y","POSTAL_CODE","4 digits; ranges by province"),
    ("NG","Nigeria","Postal Code","NNNNNN",r"^\d{6}$","6","100001","Y","POSTAL_CODE","6 digits; first 3 = delivery district"),
    ("KR","South Korea","Postal Code","NNNNN",r"^\d{5}$","5","03171","N","POSTAL_CODE","5 digits (since 2015; old format was NNN-NNN)"),
    ("IT","Italy","CAP","NNNNN",r"^\d{5}$","5","00100","Y","POSTAL_CODE","5 digits; first 2 = province"),
    ("ES","Spain","Codigo Postal","NNNNN",r"^\d{5}$","5","28001","Y","POSTAL_CODE","5 digits; first 2 = province"),
    ("NL","Netherlands","Postcode","NNNN AA",r"^\d{4}\s?[A-Z]{2}$","6-7","1011 AB","Y","POSTAL_CODE","4 digits + 2 letters; space optional"),
    ("SE","Sweden","Postnummer","NNN NN",r"^\d{3}\s?\d{2}$","5-6","111 22","N","POSTAL_CODE","5 digits; space after 3rd optional"),
    ("CH","Switzerland","PLZ/NPA","NNNN",r"^\d{4}$","4","8001","Y","POSTAL_CODE","4 digits; first digit = region (1-9)"),
    ("PL","Poland","Kod Pocztowy","NN-NNN",r"^\d{2}-\d{3}$","6","00-001","Y","POSTAL_CODE","5 digits with hyphen after 2nd"),
    ("RU","Russia","Pochtovyy Indeks","NNNNNN",r"^\d{6}$","6","101000","Y","POSTAL_CODE","6 digits; first 3 = region"),
    ("TR","Turkey","Posta Kodu","NNNNN",r"^\d{5}$","5","34000","Y","POSTAL_CODE","5 digits; first 2 = province"),
    ("PH","Philippines","ZIP Code","NNNN",r"^\d{4}$","4","1000","Y","POSTAL_CODE","4 digits"),
    ("ID","Indonesia","Kode Pos","NNNNN",r"^\d{5}$","5","10110","Y","POSTAL_CODE","5 digits; first 2 = province area"),
    ("TH","Thailand","Raha Praisani","NNNNN",r"^\d{5}$","5","10100","Y","POSTAL_CODE","5 digits; first 2 = province"),
    ("MY","Malaysia","Poskod","NNNNN",r"^\d{5}$","5","50000","Y","POSTAL_CODE","5 digits; ranges by state"),
    ("PK","Pakistan","Postal Code","NNNNN",r"^\d{5}$","5","44000","Y","POSTAL_CODE","5 digits; first 2 = postal district"),
    ("EG","Egypt","Postal Code","NNNNN",r"^\d{5}$","5","11511","Y","POSTAL_CODE","5 digits"),
    ("KE","Kenya","Postal Code","NNNNN",r"^\d{5}$","5","00100","N","POSTAL_CODE","5 digits; mainly for PO Box routing"),
    ("BD","Bangladesh","Postal Code","NNNN",r"^\d{4}$","4","1000","Y","POSTAL_CODE","4 digits; first digit = division"),
    ("IL","Israel","Mikud","NNNNNNN",r"^\d{7}$","7","6100000","Y","POSTAL_CODE","7 digits (since 2013; old was 5)"),
    ("QA","Qatar","N/A","","","","","N","","No postal code system; use PO Box or Zone/Street/Building"),
    ("KW","Kuwait","Postal Code","NNNNN",r"^\d{5}$","5","13001","N","POSTAL_CODE","5 digits"),
    ("BH","Bahrain","Postal Code","NNN or NNNN",r"^\d{3,4}$","3-4","317","N","POSTAL_CODE","3-4 digits"),
    ("OM","Oman","Postal Code","NNN",r"^\d{3}$","3","100","N","POSTAL_CODE","3 digits"),
    ("JO","Jordan","Postal Code","NNNNN",r"^\d{5}$","5","11110","Y","POSTAL_CODE","5 digits"),
    ("NZ","New Zealand","Postcode","NNNN",r"^\d{4}$","4","6011","N","POSTAL_CODE","4 digits"),
    ("CL","Chile","Codigo Postal","NNNNNNN",r"^\d{7}$","7","8320000","Y","POSTAL_CODE","7 digits"),
    ("CO","Colombia","Codigo Postal","NNNNNN",r"^\d{6}$","6","110111","Y","POSTAL_CODE","6 digits; first 2 = department"),
    ("PE","Peru","Codigo Postal","NNNNN",r"^\d{5}$","5","15001","Y","POSTAL_CODE","5 digits; first 2 = department"),
    ("AR","Argentina","CPA","ANNNNAAA",r"^[A-Z]\d{4}[A-Z]{3}$","8","C1420ABC","Y","POSTAL_CODE","CPA: Letter + 4 digits + 3 letters (old: 4 digits)"),
    ("VN","Viet Nam","Ma Buu Chinh","NNNNNN",r"^\d{6}$","6","100000","Y","POSTAL_CODE","6 digits; first 2 = province"),
    ("IE","Ireland","Eircode","ANN ANNN",r"^[A-Z]\d[0-9W]\s?[A-Z0-9]{4}$","7-8","D02 AF30","N","POSTAL_CODE","7 chars; routing key + unique ID; introduced 2015"),
    ("AT","Austria","PLZ","NNNN",r"^\d{4}$","4","1010","Y","POSTAL_CODE","4 digits; first digit = region"),
    ("BE","Belgium","Code Postal","NNNN",r"^\d{4}$","4","1000","Y","POSTAL_CODE","4 digits; 1xxx Brussels, 2-3xxx Flanders, 4-9xxx Wallonia"),
    ("PT","Portugal","Codigo Postal","NNNN-NNN",r"^\d{4}-\d{3}$","8","1000-001","Y","POSTAL_CODE","7 digits with hyphen; first 4 = locality"),
    ("GR","Greece","TK","NNN NN",r"^\d{3}\s?\d{2}$","5-6","104 31","Y","POSTAL_CODE","5 digits"),
    ("CZ","Czechia","PSC","NNN NN",r"^\d{3}\s?\d{2}$","5-6","110 00","Y","POSTAL_CODE","5 digits; space after 3rd"),
    ("HU","Hungary","Iranyitoszam","NNNN",r"^\d{4}$","4","1011","Y","POSTAL_CODE","4 digits; first digit = region"),
    ("DK","Denmark","Postnummer","NNNN",r"^\d{4}$","4","1000","N","POSTAL_CODE","4 digits"),
    ("FI","Finland","Postinumero","NNNNN",r"^\d{5}$","5","00100","N","POSTAL_CODE","5 digits"),
    ("NO","Norway","Postnummer","NNNN",r"^\d{4}$","4","0001","N","POSTAL_CODE","4 digits"),
    ("RO","Romania","Cod Postal","NNNNNN",r"^\d{6}$","6","010011","Y","POSTAL_CODE","6 digits; first digit = region"),
]
# fmt: on

# ═══════════════════════════════════════════════════════════════════════════
# SHEET 7: TAX IDENTIFICATION NUMBER FORMATS
# Country-specific tax ID / national ID formats for ERP data conversion
# ═══════════════════════════════════════════════════════════════════════════

TAX_ID_HEADERS = [
    "COUNTRY_CODE_A2",       # ISO 3166-1 alpha-2
    "COUNTRY_NAME",          # Country name
    "TAX_ID_TYPE",           # Type code (TIN, VAT, PAN, SSN, etc.)
    "TAX_ID_NAME",           # Full name
    "ISSUED_TO",             # Individual / Business / Both
    "FORMAT",                # Human-readable format
    "REGEX",                 # Validation regex
    "LENGTH",                # Character length
    "CHECK_DIGIT",           # Y/N — has check digit algorithm
    "EXAMPLE",               # Example (masked/sample)
    "ORACLE_FIELD",          # Oracle Fusion HCM/ERP field mapping
    "NOTES",                 # Data conversion notes
]
TAX_ID_WIDTHS = [18, 30, 14, 40, 12, 30, 40, 10, 12, 25, 30, 50]

# fmt: off
TAX_ID_FORMATS = [
    # United States
    ("US","United States","SSN","Social Security Number","Individual","NNN-NN-NNNN",r"^\d{3}-?\d{2}-?\d{4}$","9","Y","123-45-6789","NATIONAL_IDENTIFIER","9 digits; never starts with 000/666/9xx"),
    ("US","United States","EIN","Employer Identification Number","Business","NN-NNNNNNN",r"^\d{2}-?\d{7}$","9","Y","12-3456789","TAX_REGISTRATION_NUMBER","9 digits; issued by IRS"),
    ("US","United States","ITIN","Individual Taxpayer ID Number","Individual","9NN-NN-NNNN",r"^9\d{2}-?\d{2}-?\d{4}$","9","Y","912-34-5678","NATIONAL_IDENTIFIER","Starts with 9; for non-resident aliens"),
    # United Kingdom
    ("GB","United Kingdom","NINO","National Insurance Number","Individual","AANNNNNA",r"^[A-Z]{2}\d{6}[A-D]$","9","Y","QQ 12 34 56 A","NATIONAL_IDENTIFIER","2 letters + 6 digits + 1 letter (A-D)"),
    ("GB","United Kingdom","UTR","Unique Taxpayer Reference","Both","NNNNNNNNNN",r"^\d{10}$","10","Y","1234567890","TAX_REGISTRATION_NUMBER","10 digits; issued by HMRC"),
    ("GB","United Kingdom","VAT","VAT Registration Number","Business","GB NNNNNNNNN",r"^GB\d{9}$","11","Y","GB123456789","TAX_REGISTRATION_NUMBER","GB prefix + 9 digits"),
    # India
    ("IN","India","PAN","Permanent Account Number","Both","AAAPANNNNC",r"^[A-Z]{5}\d{4}[A-Z]$","10","Y","ABCDE1234F","TAX_REGISTRATION_NUMBER","5 letters + 4 digits + 1 letter; 4th char = holder type"),
    ("IN","India","GSTIN","Goods & Services Tax ID","Business","NNAAAAAAAAANNZN",r"^\d{2}[A-Z]{5}\d{4}[A-Z]\d[A-Z\d][A-Z\d]$","15","Y","22AAAAA0000A1Z5","TAX_REGISTRATION_NUMBER","State code (2) + PAN (10) + entity + Z + checksum"),
    ("IN","India","AADHAAR","Aadhaar Number","Individual","NNNN NNNN NNNN",r"^\d{12}$","12","Y","2345 6789 0123","NATIONAL_IDENTIFIER","12 digits; Verhoeff check; does NOT start with 0 or 1"),
    ("IN","India","CIN","Corporate Identity Number","Business","ANNNNAAYYYYAAANNNNNN",r"^[UL]\d{5}[A-Z]{2}\d{4}[A-Z]{3}\d{6}$","21","Y","U12345MH2020PTC123456","TAX_REGISTRATION_NUMBER","U/L + 5 digits + state + year + entity type + 6 digits"),
    ("IN","India","TAN","Tax Deduction Account Number","Business","AAAANNNNNA",r"^[A-Z]{4}\d{5}[A-Z]$","10","Y","MUMM12345A","TAX_REGISTRATION_NUMBER","4 letters + 5 digits + 1 letter"),
    # Germany
    ("DE","Germany","Steuer-ID","Steuerliche Identifikationsnummer","Individual","NNNNNNNNNNN",r"^\d{11}$","11","Y","12345678901","NATIONAL_IDENTIFIER","11 digits; permanent; issued at birth/registration"),
    ("DE","Germany","USt-IdNr","Umsatzsteuer-Identifikationsnummer","Business","DENNNNNNNNN",r"^DE\d{9}$","11","Y","DE123456789","TAX_REGISTRATION_NUMBER","DE prefix + 9 digits; EU VAT"),
    # France
    ("FR","France","NIR","Numero d'Inscription au Repertoire","Individual","N NN NN NN NNN NNN NN",r"^[12]\d{2}(0[1-9]|1[0-2])\d{2}\d{3}\d{3}\d{2}$","15","Y","1 85 01 75 123 456 78","NATIONAL_IDENTIFIER","15 digits; starts 1 (M) or 2 (F); includes birthdate"),
    ("FR","France","SIREN","SIREN Number","Business","NNN NNN NNN",r"^\d{9}$","9","Y","123 456 789","TAX_REGISTRATION_NUMBER","9 digits; Luhn check"),
    ("FR","France","TVA","TVA Intra-communautaire","Business","FRNN NNNNNNNNN",r"^FR\d{2}\d{9}$","13","Y","FR12 123456789","TAX_REGISTRATION_NUMBER","FR + 2 check digits + SIREN"),
    # Australia
    ("AU","Australia","TFN","Tax File Number","Both","NNN NNN NNN",r"^\d{8,9}$","8-9","Y","123 456 789","TAX_REGISTRATION_NUMBER","8 or 9 digits; check digit algorithm"),
    ("AU","Australia","ABN","Australian Business Number","Business","NN NNN NNN NNN",r"^\d{11}$","11","Y","51 824 753 556","TAX_REGISTRATION_NUMBER","11 digits; first 2 are check digits"),
    # Canada
    ("CA","Canada","SIN","Social Insurance Number","Individual","NNN-NNN-NNN",r"^\d{9}$","9","Y","123-456-789","NATIONAL_IDENTIFIER","9 digits; Luhn algorithm"),
    ("CA","Canada","BN","Business Number","Business","NNNNNNNNNRPNNNN",r"^\d{9}[A-Z]{2}\d{4}$","15","Y","123456789RP0001","TAX_REGISTRATION_NUMBER","9-digit root + program ID + reference"),
    # Japan
    ("JP","Japan","My Number","Individual Number (Kojin Bango)","Individual","NNNN NNNN NNNN",r"^\d{12}$","12","Y","1234 5678 9012","NATIONAL_IDENTIFIER","12 digits; check digit"),
    ("JP","Japan","Corporate Number","Hojin Bango","Business","N-NNNN-NNNN-NNNN",r"^\d{13}$","13","Y","1-1234-5678-9012","TAX_REGISTRATION_NUMBER","13 digits; first is check digit"),
    # China
    ("CN","China","Shenfenzheng","Resident Identity Card Number","Individual","NNNNNNNNNNNNNNNNNN",r"^\d{17}[\dX]$","18","Y","110101199001011234","NATIONAL_IDENTIFIER","18 chars; last may be X; includes birthdate + region"),
    ("CN","China","USCC","Unified Social Credit Code","Business","ANNNNNNNNNNNNNNNNN",r"^[0-9A-Z]{18}$","18","Y","91110000MA12345X78","TAX_REGISTRATION_NUMBER","18 chars; alphanumeric"),
    # Brazil
    ("BR","Brazil","CPF","Cadastro de Pessoas Fisicas","Individual","NNN.NNN.NNN-NN",r"^\d{3}\.?\d{3}\.?\d{3}-?\d{2}$","11","Y","123.456.789-09","NATIONAL_IDENTIFIER","11 digits; 2 check digits"),
    ("BR","Brazil","CNPJ","Cadastro Nacional Pessoa Juridica","Business","NN.NNN.NNN/NNNN-NN",r"^\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}$","14","Y","12.345.678/0001-95","TAX_REGISTRATION_NUMBER","14 digits; 2 check digits"),
    # Mexico
    ("MX","Mexico","CURP","Clave Unica de Registro de Poblacion","Individual","AAAA NNNNNN ANNNNN",r"^[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z\d]{2}$","18","Y","GARC850101HDFRRL09","NATIONAL_IDENTIFIER","18 chars; name+birthdate+gender+state+consonants"),
    ("MX","Mexico","RFC","Registro Federal de Contribuyentes","Both","AAAA NNNNNN NNN",r"^[A-Z&]{3,4}\d{6}[A-Z\d]{3}$","12-13","Y","GARC850101AB1","TAX_REGISTRATION_NUMBER","Individual: 13 chars; Business: 12 chars"),
    # Saudi Arabia
    ("SA","Saudi Arabia","TIN","Tax Identification Number","Both","NNNNNNNNNN",r"^3\d{9}$","10","Y","3123456789","TAX_REGISTRATION_NUMBER","10 digits; starts with 3; ZATCA issued"),
    ("SA","Saudi Arabia","National ID","Iqama / National ID","Individual","NNNNNNNNNN",r"^[12]\d{9}$","10","Y","1012345678","NATIONAL_IDENTIFIER","10 digits; Saudi starts 1, expat starts 2"),
    # UAE
    ("AE","United Arab Emirates","TRN","Tax Registration Number","Business","NNNNNNNNNNNNNNN",r"^\d{15}$","15","Y","100234567890003","TAX_REGISTRATION_NUMBER","15 digits; issued by FTA"),
    ("AE","United Arab Emirates","Emirates ID","Identity Card Number","Individual","NNN-NNNN-NNNNNNN-N",r"^\d{3}-\d{4}-\d{7}-\d$","15","Y","784-1990-1234567-1","NATIONAL_IDENTIFIER","15 digits; 784 prefix for UAE"),
    # Singapore
    ("SG","Singapore","NRIC","National Registration IC","Individual","ANNNNNNNC",r"^[STFG]\d{7}[A-Z]$","9","Y","S1234567D","NATIONAL_IDENTIFIER","Letter + 7 digits + check letter; S/T=citizen, F/G=foreigner"),
    ("SG","Singapore","UEN","Unique Entity Number","Business","Various",r"^\d{8}[A-Z]$|^[12]\d{8}[A-Z]$|^T\d{2}[A-Z]{2}\d{4}[A-Z]$","9-10","Y","200312345A","TAX_REGISTRATION_NUMBER","Business/entity registration; multiple formats"),
    # South Africa
    ("ZA","South Africa","ID Number","National Identity Number","Individual","NNNNNNNNNNNN N",r"^\d{13}$","13","Y","8501015009087","NATIONAL_IDENTIFIER","13 digits; includes DOB + gender + citizenship"),
    ("ZA","South Africa","VAT","VAT Registration Number","Business","NNNNNNNNNN",r"^\d{10}$","10","Y","4123456789","TAX_REGISTRATION_NUMBER","10 digits; starts with 4"),
    # South Korea
    ("KR","South Korea","RRN","Resident Registration Number","Individual","NNNNNN-NNNNNNN",r"^\d{6}-[1-4]\d{6}$","13","Y","850101-1234567","NATIONAL_IDENTIFIER","6 (DOB) + 7 (gender+region); sensitive"),
    ("KR","South Korea","BRN","Business Registration Number","Business","NNN-NN-NNNNN",r"^\d{3}-\d{2}-\d{5}$","10","Y","123-45-67890","TAX_REGISTRATION_NUMBER","10 digits; 3-2-5 format"),
    # Italy
    ("IT","Italy","Codice Fiscale","Codice Fiscale","Individual","AAAAAA NNANN NNNNA",r"^[A-Z]{6}\d{2}[A-Z]\d{2}[A-Z]\d{3}[A-Z]$","16","Y","RSSMRA85A01H501Z","NATIONAL_IDENTIFIER","16 chars; surname+name+DOB+birthplace+check"),
    ("IT","Italy","P.IVA","Partita IVA","Business","IT NNNNNNNNNNN",r"^IT\d{11}$","13","Y","IT12345678901","TAX_REGISTRATION_NUMBER","IT + 11 digits"),
    # Spain
    ("ES","Spain","DNI","Documento Nacional de Identidad","Individual","NNNNNNNNA",r"^\d{8}[A-Z]$","9","Y","12345678Z","NATIONAL_IDENTIFIER","8 digits + check letter (mod 23)"),
    ("ES","Spain","NIF","Numero de Identificacion Fiscal","Both","ANNNNNNNC",r"^[A-HJ-NP-SUVW]\d{7}[A-J\d]$","9","Y","B12345678","TAX_REGISTRATION_NUMBER","Letter (entity type) + 7 digits + check"),
    ("ES","Spain","NIE","Numero de Identidad de Extranjero","Individual","ANNNNNNNA",r"^[XYZ]\d{7}[A-Z]$","9","Y","X1234567L","NATIONAL_IDENTIFIER","X/Y/Z + 7 digits + check letter; for foreigners"),
    # Netherlands
    ("NL","Netherlands","BSN","Burgerservicenummer","Individual","NNNNNNNNN",r"^\d{9}$","9","Y","123456789","NATIONAL_IDENTIFIER","9 digits; 11-test check"),
    ("NL","Netherlands","BTW","BTW-identificatienummer","Business","NLNNNNNNNNNBNN",r"^NL\d{9}B\d{2}$","14","Y","NL123456789B01","TAX_REGISTRATION_NUMBER","NL + 9 digits + B + 2 digits"),
    # Switzerland
    ("CH","Switzerland","AHV","AHV-Versichertennummer","Individual","NNN.NNNN.NNNN.NN",r"^756\.\d{4}\.\d{4}\.\d{2}$","13","Y","756.1234.5678.97","NATIONAL_IDENTIFIER","13 digits; starts with 756 (CH country code)"),
    ("CH","Switzerland","UID","Unternehmens-Identifikationsnummer","Business","CHE-NNN.NNN.NNN",r"^CHE-\d{3}\.\d{3}\.\d{3}$","12","Y","CHE-123.456.789","TAX_REGISTRATION_NUMBER","CHE prefix + 9 digits"),
    # Russia
    ("RU","Russia","INN","Individualnyj Nomer Nalogoplatelshchika","Both","NNNNNNNNNN(NN)",r"^\d{10}(\d{2})?$","10-12","Y","1234567890","TAX_REGISTRATION_NUMBER","10 digits (business) or 12 (individual)"),
    # Poland
    ("PL","Poland","PESEL","National Identification Number","Individual","NNNNNNNNNNN",r"^\d{11}$","11","Y","85010112345","NATIONAL_IDENTIFIER","11 digits; includes DOB"),
    ("PL","Poland","NIP","Numer Identyfikacji Podatkowej","Business","NNN-NNN-NN-NN",r"^\d{10}$","10","Y","123-456-78-90","TAX_REGISTRATION_NUMBER","10 digits"),
    # Turkey
    ("TR","Turkey","TC Kimlik","TC Kimlik Numarasi","Individual","NNNNNNNNNNN",r"^[1-9]\d{10}$","11","Y","12345678901","NATIONAL_IDENTIFIER","11 digits; cannot start with 0"),
    ("TR","Turkey","VKN","Vergi Kimlik Numarasi","Business","NNNNNNNNNN",r"^\d{10}$","10","Y","1234567890","TAX_REGISTRATION_NUMBER","10 digits"),
    # Israel
    ("IL","Israel","Mispar Zehut","Identity Number","Individual","NNNNNNNNN",r"^\d{9}$","9","Y","012345678","NATIONAL_IDENTIFIER","9 digits; Luhn-like check"),
    # Pakistan
    ("PK","Pakistan","CNIC","Computerized National ID Card","Individual","NNNNN-NNNNNNN-N",r"^\d{5}-\d{7}-\d$","13","Y","35201-1234567-1","NATIONAL_IDENTIFIER","13 digits; region + sequential + check"),
    ("PK","Pakistan","NTN","National Tax Number","Business","NNNNNNN",r"^\d{7}$","7","Y","1234567","TAX_REGISTRATION_NUMBER","7 digits"),
    # Nigeria
    ("NG","Nigeria","NIN","National Identification Number","Individual","NNNNNNNNNNN",r"^\d{11}$","11","Y","12345678901","NATIONAL_IDENTIFIER","11 digits"),
    ("NG","Nigeria","TIN","Tax Identification Number","Both","NNNNNNNN-NNNN",r"^\d{8}-\d{4}$","12","Y","12345678-0001","TAX_REGISTRATION_NUMBER","8 digits + 4 digit suffix"),
    # Egypt
    ("EG","Egypt","National ID","National ID Number","Individual","NNNNNNNNNNNNNN",r"^\d{14}$","14","Y","28501011234567","NATIONAL_IDENTIFIER","14 digits; century+DOB+governorate+seq+check"),
    # Kenya
    ("KE","Kenya","PIN","Personal Identification Number","Both","ANNNNNNNNNA",r"^[AP]\d{9}[A-Z]$","11","Y","A012345678B","TAX_REGISTRATION_NUMBER","Letter + 9 digits + letter; A=individual, P=company"),
    # Bangladesh
    ("BD","Bangladesh","NID","National Identity Card","Individual","NNNNNNNNNN or NNNNNNNNNNNNNNNNN",r"^\d{10}$|^\d{17}$","10 or 17","Y","1234567890","NATIONAL_IDENTIFIER","Old: 10 digits; New (smart): 17 digits"),
    ("BD","Bangladesh","eTIN","Electronic Tax ID Number","Both","NNNNNNNNNNNN",r"^\d{12}$","12","Y","123456789012","TAX_REGISTRATION_NUMBER","12 digits"),
    # Philippines
    ("PH","Philippines","TIN","Tax Identification Number","Both","NNN-NNN-NNN-NNN",r"^\d{9,12}$","9-12","Y","123-456-789-000","TAX_REGISTRATION_NUMBER","9 digits (individual) or 12 digits (branch)"),
    # Indonesia
    ("ID","Indonesia","NIK","Nomor Induk Kependudukan","Individual","NNNNNNNNNNNNNNNN",r"^\d{16}$","16","Y","3201011234560001","NATIONAL_IDENTIFIER","16 digits; province+city+DOB+seq"),
    ("ID","Indonesia","NPWP","Nomor Pokok Wajib Pajak","Both","NN.NNN.NNN.N-NNN.NNN",r"^\d{2}\.\d{3}\.\d{3}\.\d-\d{3}\.\d{3}$","15","Y","01.234.567.8-012.000","TAX_REGISTRATION_NUMBER","15 digits; tax office + branch"),
    # Thailand
    ("TH","Thailand","National ID","Lek Pracham Tua Prachachon","Individual","N-NNNN-NNNNN-NN-N",r"^\d{13}$","13","Y","1-1234-56789-01-2","NATIONAL_IDENTIFIER","13 digits"),
    ("TH","Thailand","Tax ID","Tax Identification Number","Business","NNNNNNNNNNNNN",r"^\d{13}$","13","Y","0105555012345","TAX_REGISTRATION_NUMBER","13 digits; same as juristic person registration"),
    # Malaysia
    ("MY","Malaysia","NRIC","MyKad Number","Individual","NNNNNN-NN-NNNN",r"^\d{6}-\d{2}-\d{4}$","12","Y","850101-14-1234","NATIONAL_IDENTIFIER","DOB (6) + birthplace (2) + seq (4)"),
    # Vietnam
    ("VN","Viet Nam","CCCD","Citizen Identity Card","Individual","NNNNNNNNNNNN",r"^\d{12}$","12","Y","079012345678","NATIONAL_IDENTIFIER","12 digits; province code + DOB century + gender + seq"),
    ("VN","Viet Nam","MST","Ma So Thue","Both","NNNNNNNNNN(-NNN)",r"^\d{10}(-\d{3})?$","10-14","Y","0123456789-001","TAX_REGISTRATION_NUMBER","10 digits (+ optional 3-digit branch)"),
    # Qatar
    ("QA","Qatar","QID","Qatar ID Number","Individual","NNNNNNNNNNN",r"^\d{11}$","11","Y","28412345678","NATIONAL_IDENTIFIER","11 digits"),
    # Kuwait
    ("KW","Kuwait","Civil ID","Civil ID Number","Individual","NNNNNNNNNNNN",r"^\d{12}$","12","Y","285010112345","NATIONAL_IDENTIFIER","12 digits; includes birthdate"),
    # Bahrain
    ("BH","Bahrain","CPR","Central Population Registry","Individual","NNNNNNNNN",r"^\d{9}$","9","Y","851234567","NATIONAL_IDENTIFIER","9 digits"),
    # Oman
    ("OM","Oman","Civil ID","Civil ID Number","Individual","NNNNNNNN",r"^\d{8}$","8","Y","12345678","NATIONAL_IDENTIFIER","8 digits"),
    # Jordan
    ("JO","Jordan","National ID","National Number","Individual","NNNNNNNNNN",r"^\d{10}$","10","Y","9851234567","NATIONAL_IDENTIFIER","10 digits"),
    # New Zealand
    ("NZ","New Zealand","IRD","Inland Revenue Number","Both","NNN-NNN-NNN",r"^\d{8,9}$","8-9","Y","12-345-678","TAX_REGISTRATION_NUMBER","8 or 9 digits; check digit mod 11"),
]
# fmt: on

# ═══════════════════════════════════════════════════════════════════════════
# SHEET 8: UNITS OF MEASURE (UNECE Rec 20 / ISO 80000)
# Standard UOM codes for ERP data conversion / Oracle Fusion
# ═══════════════════════════════════════════════════════════════════════════

UOM_HEADERS = [
    "UOM_CODE",            # UNECE Rec 20 common code
    "UOM_SYMBOL",          # Standard symbol
    "UOM_NAME",            # Full name
    "UOM_CATEGORY",        # Category / dimension
    "SI_BASE",             # Y/N — SI base or derived unit
    "CONVERSION_FACTOR",   # Conversion to base unit
    "BASE_UOM",            # Base unit for conversion
    "ORACLE_UOM_CODE",     # Oracle Fusion UOM code
    "ISO_STANDARD",        # ISO standard reference
    "NOTES",               # Usage notes for ERP migration
]
UOM_WIDTHS = [14, 12, 35, 20, 8, 22, 14, 18, 22, 50]

# fmt: off
# (code, symbol, name, category, si_base, conversion, base_uom, oracle_code, iso_std, notes)
UOM_STANDARDS = [
    # ── Length / Distance ──
    ("MTR","m","Metre","Length","Y","1","MTR","M","ISO 80000-3","SI base unit of length"),
    ("CMT","cm","Centimetre","Length","N","0.01","MTR","CM","ISO 80000-3","1/100 metre"),
    ("MMT","mm","Millimetre","Length","N","0.001","MTR","MM","ISO 80000-3","1/1000 metre"),
    ("KMT","km","Kilometre","Length","N","1000","MTR","KM","ISO 80000-3","1000 metres"),
    ("INH","in","Inch","Length","N","0.0254","MTR","IN","ISO 80000-3","Imperial; 25.4 mm"),
    ("FOT","ft","Foot","Length","N","0.3048","MTR","FT","ISO 80000-3","Imperial; 12 inches"),
    ("YRD","yd","Yard","Length","N","0.9144","MTR","YD","ISO 80000-3","Imperial; 3 feet"),
    ("SMI","mi","Statute Mile","Length","N","1609.344","MTR","MI","ISO 80000-3","5280 feet"),
    ("NMI","nmi","Nautical Mile","Length","N","1852","MTR","NMI","ISO 80000-3","Navigation; 1852 metres"),
    ("A11","µm","Micrometre","Length","N","0.000001","MTR","UM","ISO 80000-3","1/1000000 metre; semiconductor/precision"),
    # ── Mass / Weight ──
    ("KGM","kg","Kilogram","Mass","Y","1","KGM","KG","ISO 80000-4","SI base unit of mass"),
    ("GRM","g","Gram","Mass","N","0.001","KGM","G","ISO 80000-4","1/1000 kilogram"),
    ("MGM","mg","Milligram","Mass","N","0.000001","KGM","MG","ISO 80000-4","1/1000 gram; pharma"),
    ("TNE","t","Metric Tonne","Mass","N","1000","KGM","T","ISO 80000-4","1000 kilograms"),
    ("LBR","lb","Pound","Mass","N","0.453592","KGM","LB","ISO 80000-4","Imperial; avoirdupois"),
    ("ONZ","oz","Ounce","Mass","N","0.0283495","KGM","OZ","ISO 80000-4","Imperial; 1/16 pound"),
    ("STN","ton","Short Ton (US)","Mass","N","907.185","KGM","STON","UNECE Rec 20","US ton; 2000 pounds"),
    ("LTN","ton","Long Ton (UK)","Mass","N","1016.05","KGM","LTON","UNECE Rec 20","Imperial ton; 2240 pounds"),
    ("MC","µg","Microgram","Mass","N","0.000000001","KGM","MCG","ISO 80000-4","1/1000 milligram"),
    ("CWI","cwt","Hundredweight (US)","Mass","N","45.3592","KGM","CWT","UNECE Rec 20","US; 100 pounds"),
    # ── Volume / Capacity ──
    ("LTR","l","Litre","Volume","N","0.001","MTQ","L","ISO 80000-3","1 cubic decimetre"),
    ("MLT","ml","Millilitre","Volume","N","0.000001","MTQ","ML","ISO 80000-3","1/1000 litre"),
    ("MTQ","m³","Cubic Metre","Volume","Y","1","MTQ","M3","ISO 80000-3","SI derived; volume"),
    ("CMQ","cm³","Cubic Centimetre","Volume","N","0.000001","MTQ","CM3","ISO 80000-3","= 1 millilitre"),
    ("GLI","gal","Gallon (UK)","Volume","N","0.00454609","MTQ","GALI","UNECE Rec 20","Imperial gallon; 4.546 litres"),
    ("GLL","gal","Gallon (US)","Volume","N","0.00378541","MTQ","GALU","UNECE Rec 20","US liquid gallon; 3.785 litres"),
    ("QTI","qt","Quart (UK)","Volume","N","0.00113652","MTQ","QTI","UNECE Rec 20","1/4 imperial gallon"),
    ("QTL","qt","Quart (US)","Volume","N","0.000946353","MTQ","QTU","UNECE Rec 20","1/4 US gallon"),
    ("OZI","fl oz","Fluid Ounce (UK)","Volume","N","0.0000284131","MTQ","FOI","UNECE Rec 20","Imperial fluid ounce"),
    ("OZA","fl oz","Fluid Ounce (US)","Volume","N","0.0000295735","MTQ","FOU","UNECE Rec 20","US fluid ounce"),
    ("PTI","pt","Pint (UK)","Volume","N","0.000568261","MTQ","PTI","UNECE Rec 20","Imperial pint"),
    ("PTL","pt","Pint (US)","Volume","N","0.000473176","MTQ","PTU","UNECE Rec 20","US liquid pint"),
    ("BLL","bbl","Barrel (petroleum)","Volume","N","0.158987","MTQ","BBL","UNECE Rec 20","42 US gallons; oil industry"),
    # ── Area ──
    ("MTK","m²","Square Metre","Area","Y","1","MTK","M2","ISO 80000-3","SI derived; area"),
    ("CMK","cm²","Square Centimetre","Area","N","0.0001","MTK","CM2","ISO 80000-3","1/10000 sq metre"),
    ("KMK","km²","Square Kilometre","Area","N","1000000","MTK","KM2","ISO 80000-3","1 million sq metres"),
    ("INK","in²","Square Inch","Area","N","0.00064516","MTK","IN2","ISO 80000-3","Imperial"),
    ("FTK","ft²","Square Foot","Area","N","0.092903","MTK","FT2","ISO 80000-3","Imperial; 144 sq inches"),
    ("YDK","yd²","Square Yard","Area","N","0.836127","MTK","YD2","ISO 80000-3","Imperial; 9 sq feet"),
    ("ACR","ac","Acre","Area","N","4046.86","MTK","ACR","UNECE Rec 20","4840 sq yards"),
    ("HAR","ha","Hectare","Area","N","10000","MTK","HA","ISO 80000-3","10000 sq metres"),
    # ── Time ──
    ("SEC","s","Second","Time","Y","1","SEC","S","ISO 80000-3","SI base unit of time"),
    ("MIN","min","Minute","Time","N","60","SEC","MIN","ISO 80000-3","60 seconds"),
    ("HUR","h","Hour","Time","N","3600","SEC","HR","ISO 80000-3","3600 seconds"),
    ("DAY","d","Day","Time","N","86400","SEC","DAY","ISO 80000-3","24 hours"),
    ("WEE","wk","Week","Time","N","604800","SEC","WK","UNECE Rec 20","7 days"),
    ("MON","mo","Month","Time","N","~2629800","SEC","MON","UNECE Rec 20","Average ~30.44 days"),
    ("ANN","yr","Year","Time","N","~31557600","SEC","YR","UNECE Rec 20","Average ~365.25 days"),
    # ── Temperature ──
    ("CEL","°C","Degree Celsius","Temperature","N","K - 273.15","KEL","C","ISO 80000-5","Celsius = Kelvin - 273.15"),
    ("KEL","K","Kelvin","Temperature","Y","1","KEL","K","ISO 80000-5","SI base unit of temperature"),
    ("FAH","°F","Degree Fahrenheit","Temperature","N","(F-32)*5/9 + 273.15","KEL","F","ISO 80000-5","Fahrenheit; US/Liberia/Myanmar"),
    # ── Speed / Velocity ──
    ("MTS","m/s","Metre per Second","Speed","Y","1","MTS","M_S","ISO 80000-3","SI derived"),
    ("KMH","km/h","Kilometre per Hour","Speed","N","0.277778","MTS","KMH","ISO 80000-3","Common road speed"),
    ("HM","mph","Mile per Hour","Speed","N","0.44704","MTS","MPH","UNECE Rec 20","US/UK road speed"),
    ("KNT","kn","Knot","Speed","N","0.514444","MTS","KN","ISO 80000-3","1 nautical mile/hour; maritime/aviation"),
    # ── Count / Quantity ──
    ("EA","ea","Each","Quantity","N","1","EA","EA","UNECE Rec 20","Discrete item count"),
    ("PR","pr","Pair","Quantity","N","2","EA","PR","UNECE Rec 20","2 items"),
    ("DZN","dz","Dozen","Quantity","N","12","EA","DZ","UNECE Rec 20","12 items"),
    ("GRO","gr","Gross","Quantity","N","144","EA","GRO","UNECE Rec 20","12 dozen = 144 items"),
    ("CEN","100","Hundred","Quantity","N","100","EA","C","UNECE Rec 20","100 items"),
    ("MIL","1000","Thousand","Quantity","N","1000","EA","M","UNECE Rec 20","1000 items"),
    ("SET","set","Set","Quantity","N","1","SET","SET","UNECE Rec 20","Defined collection of items"),
    ("KIT","kit","Kit","Quantity","N","1","KIT","KIT","UNECE Rec 20","Assembly of items for purpose"),
    ("BX","box","Box","Quantity","N","1","BX","BOX","UNECE Rec 20","Packaging unit"),
    ("CS","cs","Case","Quantity","N","1","CS","CASE","UNECE Rec 20","Packaging unit"),
    ("PK","pk","Pack","Quantity","N","1","PK","PACK","UNECE Rec 20","Packaging unit"),
    ("CT","ct","Carton","Quantity","N","1","CT","CTN","UNECE Rec 20","Packaging unit"),
    ("PL","pl","Pallet","Quantity","N","1","PL","PAL","UNECE Rec 20","Logistics unit"),
    ("RL","rl","Roll","Quantity","N","1","RL","ROLL","UNECE Rec 20","Continuous material"),
    # ── Force / Pressure / Energy ──
    ("NEW","N","Newton","Force","Y","1","NEW","N","ISO 80000-4","SI derived; kg·m/s²"),
    ("PAL","Pa","Pascal","Pressure","Y","1","PAL","PA","ISO 80000-4","SI derived; N/m²"),
    ("BAR","bar","Bar","Pressure","N","100000","PAL","BAR","ISO 80000-4","100 kPa; industrial"),
    ("PS","psi","Pound per Square Inch","Pressure","N","6894.76","PAL","PSI","UNECE Rec 20","Imperial; US engineering"),
    ("JOU","J","Joule","Energy","Y","1","JOU","J","ISO 80000-4","SI derived; N·m"),
    ("KJO","kJ","Kilojoule","Energy","N","1000","JOU","KJ","ISO 80000-4","1000 joules"),
    ("WHR","Wh","Watt-hour","Energy","N","3600","JOU","WH","ISO 80000-6","Electrical energy"),
    ("KWH","kWh","Kilowatt-hour","Energy","N","3600000","JOU","KWH","ISO 80000-6","Utility billing"),
    ("WTT","W","Watt","Power","Y","1","WTT","W","ISO 80000-6","SI derived; J/s"),
    ("KWT","kW","Kilowatt","Power","N","1000","WTT","KW","ISO 80000-6","1000 watts"),
    # ── Electrical ──
    ("AMP","A","Ampere","Electric Current","Y","1","AMP","A","ISO 80000-6","SI base unit"),
    ("VLT","V","Volt","Voltage","Y","1","VLT","V","ISO 80000-6","SI derived; W/A"),
    ("OHM","Ω","Ohm","Resistance","Y","1","OHM","OHM","ISO 80000-6","SI derived; V/A"),
    # ── Data / Information ──
    ("AD","byte","Byte","Data","N","1","AD","BYTE","IEC 80000-13","8 bits"),
    ("E34","KB","Kilobyte","Data","N","1024","AD","KB","IEC 80000-13","1024 bytes"),
    ("E35","MB","Megabyte","Data","N","1048576","AD","MB","IEC 80000-13","1024 KB"),
    ("E36","GB","Gigabyte","Data","N","1073741824","AD","GB","IEC 80000-13","1024 MB"),
    ("E37","TB","Terabyte","Data","N","1099511627776","AD","TB","IEC 80000-13","1024 GB"),
    # ── Currency / Financial (abstract units used in ERP) ──
    ("P1","%","Percent","Ratio","N","0.01","P1","PCT","UNECE Rec 20","Parts per hundred"),
    ("PPM","ppm","Parts per Million","Ratio","N","0.000001","P1","PPM","UNECE Rec 20","Quality / concentration"),
    ("E40","‰","Per Mille","Ratio","N","0.001","P1","PML","UNECE Rec 20","Parts per thousand; finance"),
    # ── Concentration ──
    ("GL","g/l","Gram per Litre","Concentration","N","1","GL","G_L","ISO 80000","Mass concentration"),
    ("MGK","mg/kg","Milligram per Kilogram","Concentration","N","0.001","GL","MG_KG","ISO 80000","= ppm by mass"),
]
# fmt: on


# ═══════════════════════════════════════════════════════════════════════════
# GENERATOR
# ═══════════════════════════════════════════════════════════════════════════

def create_workbook(output_path: str) -> None:
    wb = openpyxl.Workbook()

    # Sheet 1: Countries
    ws1 = wb.active
    ws1.title = "ISO_3166_1_Countries"
    sorted_c = sorted(COUNTRIES, key=lambda x: x[3])
    write_sheet(ws1, COUNTRY_HEADERS, sorted_c, COUNTRY_WIDTHS,
                center_cols={1,2,3,10,11,12,13,14,15,16,17,18,19}, freeze="C2")

    # Sheet 2: Subdivisions
    ws2 = wb.create_sheet("ISO_3166_2_Subdivisions")
    sorted_s = sorted(SUBDIVISIONS, key=lambda x: (x[1], x[0]))
    write_sheet(ws2, SUBDIV_HEADERS, sorted_s, SUBDIV_WIDTHS,
                center_cols={1,2,4,5}, freeze="A2")

    # Sheet 3: Currencies
    ws3 = wb.create_sheet("ISO_4217_Currencies")
    sorted_cur = sorted(CURRENCIES, key=lambda x: x[0])
    write_sheet(ws3, CURRENCY_HEADERS, sorted_cur, CURRENCY_WIDTHS,
                center_cols={1,2,4,5}, freeze="A2")

    # Sheet 4: Languages
    ws4 = wb.create_sheet("ISO_639_1_Languages")
    sorted_l = sorted(LANGUAGES, key=lambda x: x[2])
    write_sheet(ws4, LANGUAGE_HEADERS, sorted_l, LANGUAGE_WIDTHS,
                center_cols={1,2,5}, freeze="A2")

    # Sheet 5: Phone Formats
    ws5 = wb.create_sheet("Phone_Formats")
    sorted_ph = sorted(PHONE_FORMATS, key=lambda x: x[0])
    write_sheet(ws5, PHONE_HEADERS, sorted_ph, PHONE_WIDTHS,
                center_cols={1,3,9,10}, freeze="B2")

    # Sheet 6: Postal Code Formats
    ws6 = wb.create_sheet("Postal_Code_Formats")
    sorted_pc = sorted(POSTAL_CODES, key=lambda x: x[0])
    write_sheet(ws6, POSTAL_HEADERS, sorted_pc, POSTAL_WIDTHS,
                center_cols={1,6,8}, freeze="B2")

    # Sheet 7: Tax ID Formats
    ws7 = wb.create_sheet("Tax_ID_Formats")
    sorted_tax = sorted(TAX_ID_FORMATS, key=lambda x: (x[0], x[2]))
    write_sheet(ws7, TAX_ID_HEADERS, sorted_tax, TAX_ID_WIDTHS,
                center_cols={1,3,5,8,9}, freeze="B2")

    # Sheet 8: UOM Standards
    ws8 = wb.create_sheet("UOM_Standards")
    sorted_uom = sorted(UOM_STANDARDS, key=lambda x: (x[3], x[0]))
    write_sheet(ws8, UOM_HEADERS, sorted_uom, UOM_WIDTHS,
                center_cols={1,2,5,7,8}, freeze="A2")

    # Sheet 9: Summary
    ws9 = wb.create_sheet("Summary")
    summary = [
        ("DataForge AI — df_reference_master", ""),
        ("Comprehensive Global Reference Data for ERP Data Migration", ""),
        ("", ""),
        ("ISO Standard / Source", "Sheet Name", "Record Count", "Key Column"),
        ("ISO 3166-1:2020", "ISO_3166_1_Countries", str(len(COUNTRIES)), "COUNTRY_CODE_A2"),
        ("ISO 3166-2:2020", "ISO_3166_2_Subdivisions", str(len(SUBDIVISIONS)), "SUBDIVISION_CODE"),
        ("ISO 4217:2015", "ISO_4217_Currencies", str(len(CURRENCIES)), "CURRENCY_CODE"),
        ("ISO 639-1:2002", "ISO_639_1_Languages", str(len(LANGUAGES)), "LANGUAGE_CODE"),
        ("ITU-T E.164", "Phone_Formats", str(len(PHONE_FORMATS)), "COUNTRY_CODE_A2"),
        ("UPU S42 / Country-specific", "Postal_Code_Formats", str(len(POSTAL_CODES)), "COUNTRY_CODE_A2"),
        ("Country-specific", "Tax_ID_Formats", str(len(TAX_ID_FORMATS)), "COUNTRY_CODE_A2 + TAX_ID_TYPE"),
        ("UNECE Rec 20 / ISO 80000", "UOM_Standards", str(len(UOM_STANDARDS)), "UOM_CODE"),
        ("", ""),
        ("Data Conversion Cross-References", ""),
        ("Countries → Currencies", "COUNTRY_CODE_A2 ↔ CURRENCY_CODE via CURRENCY_CODE column"),
        ("Countries → Languages", "COUNTRY_CODE_A2 ↔ LANGUAGE_CODE via PRIMARY_LANGUAGE_CODE column"),
        ("Countries → Subdivisions", "COUNTRY_CODE_A2 ↔ SUBDIVISION_CODE via COUNTRY_CODE_A2 column"),
        ("Countries → Phone Formats", "COUNTRY_CODE_A2 → Phone_Formats.COUNTRY_CODE_A2"),
        ("Countries → Postal Formats", "COUNTRY_CODE_A2 → Postal_Code_Formats.COUNTRY_CODE_A2"),
        ("Countries → Tax ID Types", "COUNTRY_CODE_A2 → Tax_ID_Formats.COUNTRY_CODE_A2 (1:N)"),
        ("Currencies → Countries", "CURRENCY_CODE ↔ COUNTRY_CODE_A2 via USED_BY_COUNTRIES column"),
        ("Languages → Countries", "LANGUAGE_CODE ↔ COUNTRY_CODE_A2 via USED_BY_COUNTRIES column"),
        ("", ""),
        ("Oracle Fusion Mapping", ""),
        ("Territory Code", "= COUNTRY_CODE_A2 (ISO 3166-1 alpha-2)"),
        ("State/Province Code", "= ORACLE_STATE_CODE (ISO 3166-2 suffix)"),
        ("Address Format Style", "= ADDRESS_STYLE (US, EU, GB, AU, JP, IN, etc.)"),
        ("National Identifier", "= Tax_ID_Formats where ORACLE_FIELD = 'NATIONAL_IDENTIFIER'"),
        ("Tax Registration", "= Tax_ID_Formats where ORACLE_FIELD = 'TAX_REGISTRATION_NUMBER'"),
        ("Unit of Measure", "= UOM_Standards.ORACLE_UOM_CODE"),
        ("", ""),
        ("Data Validation Use Cases", ""),
        ("Phone number validation", "Use PHONE_REGEX from Phone_Formats sheet"),
        ("Postal code validation", "Use REGEX from Postal_Code_Formats sheet"),
        ("Tax ID validation", "Use REGEX from Tax_ID_Formats sheet — match by TAX_ID_TYPE"),
        ("Address completeness", "Cross-check: country → state → postal code format"),
        ("UOM conversion", "Use CONVERSION_FACTOR and BASE_UOM from UOM_Standards"),
        ("", ""),
        ("Purpose", "Global Reference Tables for ERP Data Migration (Platform DB)"),
        ("Import Method", "DFMiner File Import → Create/Update Global Reference Table"),
        ("Generated", "2026-03-03"),
    ]
    for r, row in enumerate(summary, 1):
        for c, val in enumerate(row if isinstance(row, tuple) else (row,), 1):
            cell = ws9.cell(row=r, column=c, value=val)
            bold_rows = {1, 2, 4, 14, 24, 32}
            cell.font = Font(name="Calibri", size=10 if r != 1 else 12,
                             bold=(r in bold_rows))
    ws9.column_dimensions["A"].width = 40
    ws9.column_dimensions["B"].width = 65
    ws9.column_dimensions["C"].width = 15
    ws9.column_dimensions["D"].width = 30

    wb.save(output_path)
    print(f"\nCreated: {output_path}")
    print(f"  Sheet 1: {len(COUNTRIES)} countries/territories (ISO 3166-1)")
    print(f"  Sheet 2: {len(SUBDIVISIONS)} subdivisions (ISO 3166-2)")
    print(f"  Sheet 3: {len(CURRENCIES)} currencies (ISO 4217)")
    print(f"  Sheet 4: {len(LANGUAGES)} languages (ISO 639-1)")
    print(f"  Sheet 5: {len(PHONE_FORMATS)} phone formats (ITU-T E.164)")
    print(f"  Sheet 6: {len(POSTAL_CODES)} postal code formats")
    print(f"  Sheet 7: {len(TAX_ID_FORMATS)} tax ID formats")
    print(f"  Sheet 8: {len(UOM_STANDARDS)} units of measure (UNECE Rec 20)")


if __name__ == "__main__":
    import os
    out = os.path.join(os.path.dirname(__file__), "df_reference_master_ISO_3166.xlsx")
    create_workbook(out)
