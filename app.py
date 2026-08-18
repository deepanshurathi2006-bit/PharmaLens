from flask import Flask, render_template, request, jsonify
import pandas as pd
import os
from collections import Counter


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)


# =========================================================
# PATHS
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_DIR = os.path.join(BASE_DIR, "data")

CSV_FILE = os.path.join(DATA_DIR, "medicines.csv")


# =========================================================
# LOAD MEDICINES
# =========================================================

def load_medicines():

    try:

        if not os.path.exists(CSV_FILE):

            print("✗ medicines.csv not found")
            print("Expected:")
            print(CSV_FILE)

            return []


        df = pd.read_csv(
            CSV_FILE,
            encoding="utf-8",
            on_bad_lines="skip"
        )


        df = df.fillna("")


        # Convert every value to string
        # so Jinja does not receive undefined values
        for column in df.columns:

            df[column] = df[column].astype(str)


        medicines = df.to_dict(
            orient="records"
        )


        return medicines


    except Exception as e:

        print("CSV loading error:", e)

        return []


# =========================================================
# HOME
# =========================================================

@app.route("/")
def home():

    medicines = load_medicines()

    return render_template(
        "index.html",
        medicines=medicines
    )


# =========================================================
# MEDICINES
# =========================================================

@app.route("/medicines")
def medicines_page():

    medicines = load_medicines()

    return render_template(
        "medicines.html",
        medicines=medicines
    )


# =========================================================
# MEDICINE DETAIL
# =========================================================

@app.route("/medicine/<medicine_name>")
def medicine_detail(medicine_name):

    medicines = load_medicines()


    search_name = (
        medicine_name
        .replace("-", " ")
        .strip()
        .lower()
    )


    found_medicine = None


    for medicine in medicines:


        generic_name = str(
            medicine.get(
                "generic_name",
                ""
            )
        ).strip().lower()


        brand_examples = str(
            medicine.get(
                "brand_examples",
                ""
            )
        ).strip().lower()


        # Generic name
        if search_name == generic_name:

            found_medicine = medicine

            break


        # Brand names
        brands = [

            brand.strip()

            for brand in brand_examples.split(";")

            if brand.strip()

        ]


        if search_name in brands:

            found_medicine = medicine

            break


    # -----------------------------------------------------
    # IMPORTANT:
    # Filename is medicine_detail.html
    # -----------------------------------------------------

    if found_medicine is None:

        return render_template(
            "medicine_detail.html",
            medicine=None
        ), 404


    return render_template(
        "medicine_detail.html",
        medicine=found_medicine
    )


# =========================================================
# ADR PAGE
# =========================================================

@app.route("/adr")
def adr():

    return render_template(
        "adr.html"
    )


# =========================================================
# INTERACTIONS PAGE
# =========================================================

@app.route("/interactions")
def interactions():

    return render_template(
        "interactions.html"
    )


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
def dashboard():

    medicines = load_medicines()


    # -----------------------------------------------------
    # TOTAL MEDICINES
    # -----------------------------------------------------

    total_medicines = len(
        medicines
    )


    # -----------------------------------------------------
    # CATEGORY COUNTS
    # -----------------------------------------------------

    category_counter = Counter()


    for medicine in medicines:

        category = str(
            medicine.get(
                "category",
                ""
            )
        ).strip()


        if category:

            category_counter[
                category
            ] += 1


    top_categories = (
        category_counter
        .most_common(10)
    )


    # -----------------------------------------------------
    # ADR COUNTS
    # -----------------------------------------------------

    adr_counter = Counter()


    for medicine in medicines:

        adr_text = str(
            medicine.get(
                "common_adrs",
                ""
            )
        ).strip()


        if not adr_text:

            continue


        # Supports semicolon-separated ADRs
        adrs = adr_text.split(";")


        for adr_name in adrs:

            adr_name = adr_name.strip()


            if adr_name:

                adr_counter[
                    adr_name
                ] += 1


    top_adrs = (
        adr_counter
        .most_common(10)
    )


    # -----------------------------------------------------
    # CHART DATA
    # -----------------------------------------------------

    category_labels = [

        item[0]

        for item in top_categories

    ]


    category_values = [

        item[1]

        for item in top_categories

    ]


    adr_labels = [

        item[0]

        for item in top_adrs

    ]


    adr_values = [

        item[1]

        for item in top_adrs

    ]


    # -----------------------------------------------------
    # DASHBOARD
    # -----------------------------------------------------

    return render_template(

        "dashboard.html",

        medicines=medicines,

        total_medicines=total_medicines,

        top_categories=top_categories,

        top_adrs=top_adrs,

        category_labels=category_labels,

        category_values=category_values,

        adr_labels=adr_labels,

        adr_values=adr_values

    )


# =========================================================
# ALL MEDICINES API
# =========================================================

@app.route("/api/medicines")
def medicines_api():

    medicines = load_medicines()

    return jsonify(
        medicines
    )


# =========================================================
# SEARCH API
# =========================================================

@app.route("/api/search")
def search_medicines():

    query = request.args.get(
        "q",
        ""
    ).strip().lower()


    medicines = load_medicines()


    if not query:

        return jsonify(
            medicines
        )


    results = []


    for medicine in medicines:


        searchable_text = " ".join([

            str(
                medicine.get(
                    "generic_name",
                    ""
                )
            ),

            str(
                medicine.get(
                    "brand_examples",
                    ""
                )
            ),

            str(
                medicine.get(
                    "category",
                    ""
                )
            ),

            str(
                medicine.get(
                    "uses",
                    ""
                )
            ),

            str(
                medicine.get(
                    "strength",
                    ""
                )
            ),

            str(
                medicine.get(
                    "dosage_form",
                    ""
                )
            ),

            str(
                medicine.get(
                    "common_adrs",
                    ""
                )
            )

        ]).lower()


        if query in searchable_text:

            results.append(
                medicine
            )


    return jsonify(
        results
    )


# =========================================================
# ADR ANALYZER API
# =========================================================

@app.route(
    "/api/adr",
    methods=["GET"]
)
def adr_analyzer():

    medicine_name = request.args.get(
        "medicine",
        ""
    ).strip().lower()


    symptom = request.args.get(
        "symptom",
        ""
    ).strip().lower()


    # -----------------------------------------------------
    # Medicine required
    # -----------------------------------------------------

    if not medicine_name:

        return jsonify({

            "success": False,

            "message":
                "Please enter a medicine name."

        }), 400


    medicines = load_medicines()


    medicine = None


    # -----------------------------------------------------
    # Find medicine
    # -----------------------------------------------------

    for item in medicines:


        generic_name = str(
            item.get(
                "generic_name",
                ""
            )
        ).strip().lower()


        brand_names = str(
            item.get(
                "brand_examples",
                ""
            )
        ).strip().lower()


        if medicine_name == generic_name:

            medicine = item

            break


        brands = [

            brand.strip()

            for brand in brand_names.split(";")

            if brand.strip()

        ]


        if medicine_name in brands:

            medicine = item

            break


    # -----------------------------------------------------
    # Not found
    # -----------------------------------------------------

    if medicine is None:

        return jsonify({

            "success": False,

            "message":
                "Medicine not found in database."

        }), 404


    # -----------------------------------------------------
    # ADR DATA
    # -----------------------------------------------------

    adrs_text = str(
        medicine.get(
            "common_adrs",
            ""
        )
    ).strip()


    adr_list = [

        adr.strip()

        for adr in adrs_text.split(";")

        if adr.strip()

    ]


    # -----------------------------------------------------
    # Symptom matching
    # -----------------------------------------------------

    possible_adr = False

    matched_adrs = []


    if symptom:

        for adr in adr_list:

            adr_lower = adr.lower()


            if (

                symptom in adr_lower

                or adr_lower in symptom

            ):

                possible_adr = True

                matched_adrs.append(
                    adr
                )


    # -----------------------------------------------------
    # Message
    # -----------------------------------------------------

    if possible_adr:

        analysis_message = (

            "The reported symptom matches "
            "a listed common ADR of this medicine. "
            "Clinical assessment is required "
            "to confirm causality."

        )

    else:

        analysis_message = (

            "The reported symptom is not listed "
            "among the common ADRs in this database. "
            "This does not completely rule out "
            "a medicine-related reaction."

        )


    # -----------------------------------------------------
    # Result
    # -----------------------------------------------------

    return jsonify({

        "success": True,

        "medicine":
            medicine.get(
                "generic_name",
                ""
            ),

        "brand_examples":
            medicine.get(
                "brand_examples",
                ""
            ),

        "strength":
            medicine.get(
                "strength",
                ""
            ),

        "dosage_form":
            medicine.get(
                "dosage_form",
                ""
            ),

        "category":
            medicine.get(
                "category",
                ""
            ),

        "uses":
            medicine.get(
                "uses",
                ""
            ),

        "common_adrs":
            adr_list,

        "reported_symptom":
            symptom,

        "possible_adr":
            possible_adr,

        "matched_adrs":
            matched_adrs,

        "message":
            analysis_message

    })


# =========================================================
# HEALTH CHECK
# =========================================================

@app.route("/api/health")
def health_check():

    medicines = load_medicines()


    return jsonify({

        "status": "online",

        "medicine_count":
            len(medicines)

    })


# =========================================================
# 404
# =========================================================

@app.errorhandler(404)
def page_not_found(error):

    return """

    <h1>404 - Page Not Found</h1>

    <p>
    The requested page does not exist.
    </p>

    <a href="/">
    Go to Home
    </a>

    """, 404


# =========================================================
# 500
# =========================================================

@app.errorhandler(500)
def internal_server_error(error):

    return """

    <h1>500 - Internal Server Error</h1>

    <p>
    Something went wrong on the server.
    </p>

    <a href="/">
    Go to Home
    </a>

    """, 500


# =========================================================
# START
# =========================================================

if __name__ == "__main__":

    print()
    print("----------------------------------------")
    print("       PHARMA LENS STARTING...")
    print("----------------------------------------")


    # -----------------------------------------------------
    # DATA FOLDER
    # -----------------------------------------------------

    if os.path.exists(DATA_DIR):

        print("✓ Data folder found")

    else:

        print("✗ Data folder not found")

        os.makedirs(
            DATA_DIR,
            exist_ok=True
        )

        print("✓ Data folder created")


    # -----------------------------------------------------
    # CSV
    # -----------------------------------------------------

    if os.path.exists(CSV_FILE):

        print("✓ medicines.csv found")


        medicines = load_medicines()


        print(
            f"✓ {len(medicines)} medicines loaded"
        )


    else:

        print("✗ WARNING: medicines.csv not found")

        print(
            "Expected location:"
        )

        print(
            CSV_FILE
        )


    print("----------------------------------------")

    print(
        "Open in browser:"
    )

    print(
        "http://127.0.0.1:5000"
    )

    print("----------------------------------------")


    app.run(

        debug=True,

        host="127.0.0.1",

        port=5000

    )