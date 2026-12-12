"""Build a clean, text-based agronomy field guide PDF for Crop Coach.

Run:
    .venv/Scripts/python.exe build_guide_pdf.py
"""
from pathlib import Path
from fpdf import FPDF

OUT_PATH = Path(__file__).resolve().parent / "data" / "guide" / "agronomy_field_guide.pdf"

SECTIONS = [
    # ---------- GENERAL (no crop keywords in headings or body) ----------
    (
        "Public Agronomy Field Guide for Cereals, Vegetables, and Fruits",
        [
            (
                "GENERAL SPRAYING AND WEATHER RULES",
                [
                    "Do not spray any crop if rain is expected within 6 hours. Rain soon after spraying washes the product off the leaves and wastes money.",
                    "Avoid spraying when wind speed is above 15 km/h because spray droplets drift into nearby fields and reduce coverage.",
                    "Spray in the early morning or late evening when temperatures are cooler and wind is calmer. Avoid spraying when air temperature is above 35 °C because high heat causes leaf scorch and fast evaporation.",
                    "Avoid spraying chemical insecticides during peak flowering hours when bees and pollinators are active in the field.",
                    "Always follow the product label or ask an agriculture extension officer for chemical doses. This guide does not give pesticide doses or chemical brand mixtures.",
                ],
            ),
            (
                "GENERAL IRRIGATION AND SOIL MOISTURE",
                [
                    "Skip or delay planned irrigation if 10 mm or more of rain is forecast in the next 24 hours.",
                    "Avoid heavy flood irrigation during strong winds above 20 km/h when tall or flowering crops can lodge and fall over.",
                    "Provide proper field drainage after heavy rain so water does not stagnate around roots for more than 12 hours, because standing water causes root rot in most field and horticultural crops.",
                    "Apply nitrogen top-dressing only when the soil is moist and no heavy rain is forecast within 24 hours, so fertilizer is not washed away.",
                ],
            ),
            (
                "WHEN TO CALL AN EXTENSION OFFICER",
                [
                    "Contact your local agriculture extension officer or Krishi Vigyan Kendra (KVK) immediately if more than a small patch of the field is affected or if symptoms are spreading fast across rows.",
                    "Seek expert help at once if plants show sudden wilting, rotting stems, unusual leaf curling, or severe pest outbreaks.",
                    "Do not guess chemical treatments or mix unknown sprays when you are unsure of the pest or disease.",
                ],
            ),
        ],
    ),
    # ---------- CEREALS ----------
    (
        None,
        [
            (
                "WHEAT IRRIGATION AND WATER MANAGEMENT",
                [
                    "Give the first irrigation to wheat 20 to 25 days after sowing at the crown root initiation stage. This stage is critical for root development and tillering.",
                    "Later irrigations in wheat are given at tillering (40 to 45 days), jointing (60 to 65 days), flowering (80 to 85 days), milk (100 to 105 days), and dough (115 to 120 days) stages.",
                    "Skip or delay wheat irrigation if 10 mm or more of rain is forecast in the next 24 hours.",
                    "Do not irrigate wheat during strong winds at the flowering or grain filling stages because heavy wet heads can lodge and fall over.",
                ],
            ),
            (
                "WHEAT PESTS DISEASES AND HARVEST",
                [
                    "Yellow stripes of powder along wheat leaves that rub off on fingers indicate yellow rust (stripe rust), especially in cool humid weather between 10 and 20 °C. Report widespread yellow rust to the extension officer at once.",
                    "Curled leaves with sticky honeydew and tiny green or black insects on wheat earheads indicate aphid attack. Check field borders early and consult an extension officer if colonies spread across many tillers.",
                    "Harvest wheat when grains are hard and moisture content drops to around 20 percent, and store dry grain below 12 percent moisture.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "RICE WATER MANAGEMENT AND FERTILIZER",
                [
                    "After transplanting rice seedlings, maintain 2 to 5 cm of standing water in the paddy field during vegetative establishment.",
                    "During active tillering and panicle initiation, keep the soil saturated to shallow flooding (2 to 3 cm) and avoid deep waterlogging above 10 cm.",
                    "Do not apply nitrogen fertilizer (urea top-dressing) to rice just before heavy rain because runoff washes nutrients out of the field.",
                    "Drain water completely from the rice field about 10 days before harvest so the crop matures evenly and the soil firms up for harvesting.",
                ],
            ),
            (
                "RICE PESTS DISEASES AND HARVEST",
                [
                    "Diamond-shaped brown spots with grey centers on rice leaves indicate leaf blast, which spreads rapidly in high humidity above 85 percent and cool nights. Drain excess nitrogen water and contact the extension officer if lesions spread.",
                    "If rice plants dry out in circular yellow-to-brown patches from the base up, check near the water line for brown planthoppers (hopper burn). Report hopper burn to the extension officer at once.",
                    "Dead central shoots (deadhearts) during vegetative growth or empty white panicles (whiteheads) at heading indicate stem borer damage. Remove egg masses early and consult an expert if damage exceeds 5 percent of tillers.",
                    "Harvest rice when 80 to 85 percent of the grains in the panicle turn straw-colored and dry grain to 14 percent moisture before storage.",
                ],
            ),
        ],
    ),
    # ---------- VEGETABLES ----------
    (
        None,
        [
            (
                "TOMATO IRRIGATION AND WEATHER CARE",
                [
                    "Irrigate tomato lightly every 4 to 6 days in summer and every 8 to 10 days in cool winter weather, keeping soil evenly moist without waterlogging.",
                    "Avoid sudden heavy watering after a dry spell in tomato because uneven soil moisture causes fruit cracking and blossom end rot.",
                    "During flowering and fruit set, temperatures above 35 °C or cold nights below 10 °C cause flower drop in tomato. Irrigate in the evening during heat waves to cool the crop canopy.",
                    "Stake tall tomato plants 25 to 30 days after transplanting and avoid overhead sprinkler irrigation during humid weather to keep leaves dry.",
                ],
            ),
            (
                "TOMATO PESTS DISEASES AND HARVEST",
                [
                    "Dark concentric target-like rings on older lower tomato leaves indicate early blight. Remove heavily spotted lower leaves, keep foliage dry, and consult an extension officer if spots move upward.",
                    "Water-soaked dark patches on tomato leaves and stems with white mold underneath during cool rainy weather indicate late blight, which can destroy a field within days. Contact the extension officer immediately.",
                    "Upward curling and yellowing of young tomato leaves with stunted plants indicate leaf curl virus spread by whiteflies. Uproot and destroy severely infected plants early and use yellow sticky traps to monitor whiteflies.",
                    "Round holes in green and ripening tomato fruits indicate fruit borer. Handpick damaged fruits early and seek expert advice if holes appear across many rows.",
                    "Harvest tomato fruits at the breaker or turning pink stage for distant markets, or full red ripe stage for local sale.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "POTATO IRRIGATION AND WEATHER CARE",
                [
                    "Give the first light irrigation to potato 10 to 12 days after planting, and irrigate every 7 to 10 days depending on soil type.",
                    "Tuber initiation (25 to 35 days after planting) and tuber bulking (45 to 70 days) are the most critical moisture stages in potato. Never let ridges crack from drought.",
                    "Earth up soil ridges around potato stems 25 to 30 days after planting so developing tubers stay covered and do not turn green in sunlight.",
                    "Stop irrigating potato 10 to 15 days before harvesting so tuber skins set firmly and do not bruise during digging.",
                ],
            ),
            (
                "POTATO PESTS DISEASES AND HARVEST",
                [
                    "Dark brown to black water-soaked patches on potato leaves and stems during cool, cloudy, or rainy weather (10 to 20 °C and high humidity above 80 percent) indicate late blight. Contact the extension officer at once because late blight spreads rapidly.",
                    "Small brown spots with concentric rings on older potato leaves indicate early blight; remove badly infected leaves and avoid overhead irrigation.",
                    "Tiny sucking aphids on the underside of potato leaves transmit viral diseases and cause leaf rolling. Use yellow sticky traps and consult an extension officer if aphids multiply.",
                    "Cut potato haulms (vines) 10 to 12 days before digging, and cure harvested tubers in shade for 7 to 10 days before bagging.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "ONION IRRIGATION AND WEATHER CARE",
                [
                    "Irrigate onion seedlings immediately after transplanting and again after 3 days to help roots establish, then water every 7 to 10 days.",
                    "Onion roots are shallow (top 15 cm of soil), so give light frequent irrigations rather than deep flooding.",
                    "Stop irrigating onion 10 to 15 days before harvest, once 50 percent of the tops fall over (neck fall), so bulbs cure well and do not rot in storage.",
                    "Drain standing rainwater immediately from onion beds because waterlogged soil causes basal rot.",
                ],
            ),
            (
                "ONION PESTS DISEASES AND HARVEST",
                [
                    "Silvery white streaks and curling tips on onion leaves indicate thrips feeding, especially in dry warm weather. Use blue sticky traps to monitor thrips and consult an extension officer if leaf tips turn brown across the plot.",
                    "Sunken purple lesions with yellow margins on onion leaves and seed stalks indicate purple blotch, common in warm humid weather. Improve air spacing and ask an extension officer before spraying.",
                    "Harvest onion bulbs when 70 to 80 percent of leaf necks bend over, then cure bulbs in shade with good airflow for 7 to 14 days before topping.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "BRINJAL IRRIGATION AND WEATHER CARE",
                [
                    "Irrigate brinjal (eggplant) every 4 to 5 days in hot summer months and every 8 to 10 days in cooler weather.",
                    "Ensure good drainage during heavy monsoon rain because brinjal roots are very sensitive to waterlogging and bacterial wilt.",
                    "Avoid spraying during morning peak bloom in brinjal so pollinating insects are not harmed.",
                ],
            ),
            (
                "BRINJAL PESTS DISEASES AND HARVEST",
                [
                    "Drooping and wilting of young brinjal shoots followed by bore holes in stems or fruits indicate shoot and fruit borer. Clip off and bury infested drooping shoots immediately and consult an extension officer if damage continues.",
                    "Sudden green wilting of whole brinjal plants without yellowing may be bacterial wilt. Uproot affected plants, avoid moving water from sick to healthy rows, and contact the extension officer.",
                    "Clustered tiny pale leaves and bushy stunted growth in brinjal indicate little leaf disease spread by leafhoppers. Remove affected plants early.",
                    "Harvest brinjal fruits while glossy and tender, before seeds harden and skin turns dull.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "CHILLI IRRIGATION AND WEATHER CARE",
                [
                    "Irrigate chilli lightly every 5 to 7 days in warm dry weather and every 10 to 12 days in cool weather.",
                    "Avoid over-watering chilli at flowering because waterlogging causes flower drop and root rot.",
                    "Hot dry winds above 35 °C can cause flower and young fruit drop in chilli; light evening irrigation helps keep humidity balanced.",
                ],
            ),
            (
                "CHILLI PESTS DISEASES AND HARVEST",
                [
                    "Upward boat-shaped curling of chilli leaves indicates thrips, while downward curling of leaves with bronze undersides indicates mites. Report spreading leaf curl to the extension officer before spraying.",
                    "Sunken circular black spots on ripening chilli pods indicate anthracnose (fruit rot), which worsens in rainy humid weather. Pick and destroy rotting pods early.",
                    "Mosaic mottling and distorted young chilli leaves indicate viral infection spread by aphids and whiteflies. Rogue out infected plants early and place yellow sticky traps.",
                    "Harvest green chillies when pods reach full size and firm gloss, or red chillies when fully bright red before drying.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "OKRA IRRIGATION AND WEATHER CARE",
                [
                    "Pre-irrigate soil before sowing okra if dry, then give light irrigation every 5 to 7 days in summer and every 10 to 12 days in mild weather.",
                    "Pod formation is critical for moisture in okra; drought stress makes pods tough, fibrous, and crooked.",
                    "During rainy season, keep furrows open so excess rainwater drains away within 6 hours.",
                ],
            ),
            (
                "OKRA PESTS DISEASES AND HARVEST",
                [
                    "Yellowed leaf veins forming a network across green okra leaves indicate yellow vein mosaic virus spread by whiteflies. Uproot infected plants immediately and install yellow sticky traps.",
                    "Bore holes in young okra shoots or pods with frass indicate shoot and fruit borer. Pick and destroy bored pods and consult an extension officer if widespread.",
                    "Yellowing and upward cupping along okra leaf margins with tiny hopping green insects underneath indicate jassids (leafhoppers).",
                    "Harvest okra pods every 2 to 3 days when 7 to 10 cm long and tender enough to snap cleanly at the tip.",
                ],
            ),
        ],
    ),
    # ---------- FRUITS ----------
    (
        None,
        [
            (
                "MANGO IRRIGATION AND FLOWERING CARE",
                [
                    "Withhold irrigation from young and bearing mango trees for 2 to 3 months before flowering (October to December in North India) to encourage good flower bud induction.",
                    "Once mango fruits reach pea size after fruit set, irrigate every 10 to 15 days through marble and egg stages to reduce fruit drop.",
                    "Stop irrigating mango trees 15 to 20 days before harvest to improve fruit sweetness and prevent skin splitting.",
                    "Never spray insecticides on mango panicles during full bloom when pollinators are visiting flowers.",
                ],
            ),
            (
                "MANGO PESTS DISEASES AND HARVEST",
                [
                    "Tiny wedge-shaped insects sucking sap from mango panicles and leaving sticky honeydew followed by black sooty mold indicate mango hoppers. Consult your extension officer early at panicle emergence.",
                    "White powdery coating on mango flower panicles and young fruits during cool cloudy weather indicates powdery mildew, which causes heavy flower and fruit drop. Contact an expert promptly.",
                    "Dark sunken spots on ripening mango fruits or blossom blight after rain indicate anthracnose.",
                    "Harvest mango fruits with a 1 to 2 cm stalk attached when shoulders rise above the stem end, avoiding sap burn on the skin.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "BANANA IRRIGATION AND WIND CARE",
                [
                    "Banana needs frequent moisture because it has shallow fibrous roots and broad leaves; irrigate every 4 to 6 days in summer and every 7 to 10 days in winter.",
                    "Banana cannot tolerate standing water; keep drainage channels clear so rainwater drains quickly and does not suffocate roots.",
                    "Prop heavy bunch-bearing banana plants with bamboo or wooden poles before strong winds above 25 km/h to prevent plants from snapping or toppling.",
                    "Remove dead and yellowing lower leaves regularly to improve airflow around the pseudostem.",
                ],
            ),
            (
                "BANANA PESTS DISEASES AND HARVEST",
                [
                    "Yellowing of older banana leaves from the margin inward, splitting at the base of the pseudostem, and reddish-brown streaks inside cut stems indicate Panama wilt (Fusarium wilt). Do not move soil or suckers from sick mats and contact the extension officer at once.",
                    "Tiny yellow streaks turning into reddish-brown spots along banana leaf veins indicate Sigatoka leaf spot in humid rainy weather; prune badly spotted leaves and seek expert guidance.",
                    "Narrow upright bunched leaves at the top of short banana plants indicate bunchy top virus spread by aphids. Uproot infected mats completely.",
                    "Harvest banana bunches when fingers look plump, ridges become rounded, and fruits reach 75 to 80 percent maturity.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "GRAPES IRRIGATION AND WEATHER CARE",
                [
                    "Irrigate grapes lightly after pruning to promote uniform bud break, then water every 5 to 7 days during active shoot growth and berry enlargement.",
                    "Reduce watering of grapes as berries begin to soften and color (veraison) so sugar accumulates and berries do not crack.",
                    "Rain or high humidity above 80 percent near harvest causes berry splitting and bunch rot in grapes; ensure canopy airflow by removing excess shading leaves.",
                ],
            ),
            (
                "GRAPES PESTS DISEASES AND HARVEST",
                [
                    "Pale oily yellow spots on the upper surface of grape leaves with white downy fungal growth underneath during humid or rainy weather indicate downy mildew. Contact an extension officer immediately because downy mildew can ruin bunches fast.",
                    "Ash-white powdery dust on grape leaves, shoots, and young berries in dry warm weather indicates powdery mildew.",
                    "Tiny brown necrotic spots on young grape shoots and bird-eye spots on berries after rain indicate anthracnose.",
                    "Harvest grape bunches in cool morning hours when berries reach full varietal color and sweetness, handling bunches only by the main stem.",
                ],
            ),
        ],
    ),
    (
        None,
        [
            (
                "CITRUS IRRIGATION AND TREE CARE",
                [
                    "Irrigate citrus trees (orange, kinnow, lemon) every 7 to 10 days in hot dry summer months and every 15 to 20 days in winter, keeping water away from direct contact with the main trunk.",
                    "Use a ring basin around the citrus drip line rather than flooding the trunk collar, because wet bark encourages gummosis (foot rot).",
                    "Maintain moisture steadily during flowering and small fruit development to prevent heavy fruit drop in citrus.",
                ],
            ),
            (
                "CITRUS PESTS DISEASES AND HARVEST",
                [
                    "Raised corky brown scabs surrounded by yellow halos on citrus leaves, twigs, and fruits indicate citrus canker, which spreads rapidly in wind-driven rain. Prune infected twigs in dry weather and ask an extension officer.",
                    "Serpentine silvery mines inside tender young citrus leaves indicate leaf miner, common on new flush shoots.",
                    "Oozing amber gum and cracking bark near the base of a citrus trunk indicate gummosis (Phytophthora root and collar rot). Keep irrigation water off the trunk and contact an extension officer.",
                    "Harvest citrus fruits by clipping the stem cleanly instead of pulling, so the rind does not tear and rot in storage.",
                ],
            ),
        ],
    ),
]


def build_pdf() -> None:
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=16)

    for title, blocks in SECTIONS:
        pdf.add_page()
        if title:
            pdf.set_font("Helvetica", "B", 15)
            pdf.multi_cell(0, 8, title)
            pdf.ln(3)
        for heading, paras in blocks:
            pdf.set_font("Helvetica", "B", 12)
            pdf.multi_cell(0, 7, heading)
            pdf.ln(1)
            pdf.set_font("Helvetica", "", 10.5)
            for p in paras:
                pdf.multi_cell(0, 5.5, p)
                pdf.ln(1.5)
            pdf.ln(3)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUT_PATH))
    print(f"Created {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    build_pdf()
