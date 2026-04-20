import streamlit as st
import pandas as pd 
import matplotlib.pyplot as plt

country = st.selectbox(
    "Select your target audience:",
    ["US", "GB", "IN", "JP", "KR", "FR", "DE", "BR", "MX", "RU", "CA"]
)
st.title("🎬 YouTube Title Analyzer")

#-------------------------------------------------------

@st.cache_data
def load_data(country):
    filename = f"{country}_Trending.csv"
    df = pd.read_csv(filename)

    df = df.dropna(subset=["title", "views", "likes", "comments"])

    return df
df = load_data(country)

#-------------------------------------------------------

@st.cache_data
def process_data(df):
    df["title_length"] = df["title"].apply(len)
    df["word_count"] = df["title"].apply(lambda x: len(x.split()))
    df["has_number"] = df["title"].str.contains(r"\d")
    df["has_exclamation"] = df["title"].str.contains("!")
    df["has_caps"] = df["title"].apply(lambda x: any(word.isupper() for word in x.split()))
    df["caps_ratio"] = df["title"].apply(
    lambda x: sum(1 for c in x if c.isupper()) / max(len(x), 1)
    )
    df["engagement_score"] = (df["likes"] + df["comments"]) / df["views"]
    df["has_question"] = df["title"].str.contains(r"\?")
    df["has_punctuation"] = df["has_exclamation"] | df["has_question"]

    return df
df = process_data(df)

#-------------------------------------------------------

median_score = df["engagement_score"].median()

#high_perf = df[df["engagement_score"] > median_score]
#low_perf = df[df["engagement_score"] <= median_score]

q90 = df["engagement_score"].quantile(0.9)
q75 = df["engagement_score"].quantile(0.75)
q25 = df["engagement_score"].quantile(0.25)

top_10 = df[df["engagement_score"] >= q90]
bottom_25 = df[df["engagement_score"] < q25]
optimal_length = top_10["title_length"].mean()

top_with_punc = top_10[top_10["has_punctuation"]]
top_without_punc = top_10[~top_10["has_punctuation"]]

bottom_with_punc = bottom_25[bottom_25["has_punctuation"]]
bottom_without_punc = bottom_25[~bottom_25["has_punctuation"]]

#-------------------------------------------------------------------


#-------------------------------------------------------

feature_diff = {}

features = ["has_number", "has_exclamation", "has_question", "caps_ratio"]

for f in features:
    feature_diff[f] = top_10[f].mean() - bottom_25[f].mean()



#-------------------------------------------------------
def get_title_features(title):
    return {
        "has_number": any(char.isdigit() for char in title),
        "has_exclamation": "!" in title,
        "has_question": "?" in title,
        "caps_ratio": sum(1 for c in title if c.isupper()) / max(len(title), 1)
    }



def analyze_title(title, feature_diff, optimal_length, top_10):
    score = 50
    suggestions = []
    breakdown = []

    length = len(title)

    # -------------------------------
    # LENGTH
    # -------------------------------
    if abs(length - optimal_length) < 10:
        score += 5
        breakdown.append("Good title length")
    else:
        suggestions.append("Adjust title length closer to trending average")
        breakdown.append("Length not optimal")

    # -------------------------------
    # NUMBER
    # -------------------------------
    has_number = any(char.isdigit() for char in title)

    if has_number:
        impact = feature_diff["has_number"] * 100
        score += impact
        breakdown.append(f"Numbers impact: {impact:.2f}")
    else:
        if feature_diff["has_number"] > 0:
            suggestions.append("Consider adding a number")
            breakdown.append("No numbers used")

    # -------------------------------
    # EXCLAMATION
    # -------------------------------
    has_exclamation = "!" in title

    if has_exclamation:
        impact = feature_diff["has_exclamation"] * 100
        score += impact
        breakdown.append(f"Excitement boost: {impact:.2f}")
    else:
        if feature_diff["has_exclamation"] > 0:
            suggestions.append("Add excitement (!)")
            breakdown.append("No excitement")

    # -------------------------------
    # QUESTION
    # -------------------------------
    has_question = "?" in title

    if has_question:
        impact = feature_diff["has_question"] * 100
        score += impact
        breakdown.append(f"Curiosity boost: {impact:.2f}")
    else:
        if feature_diff["has_question"] > 0:
            suggestions.append("Consider using a question (?)")
            breakdown.append("No question used")

    # -------------------------------
    # CAPS RATIO 
    # -------------------------------
    caps_user = sum(1 for c in title if c.isupper()) / max(len(title), 1)
    caps_high = top_10["caps_ratio"].mean()
    impact = feature_diff["caps_ratio"] * 100

    score += impact * caps_user

    if caps_user < caps_high:
        suggestions.append("Use more capital letters for emphasis")
        breakdown.append("Low capitalization")
    else:
        breakdown.append(f"Caps impact: {impact:.2f}")

    # -------------------------------
    # FINAL SCORE
    # -------------------------------
    score = max(0, min(int(score), 100))

    return score, suggestions, breakdown


def show_comparison(feature_name, label, top_10, bottom_25):
    high = top_10[feature_name].mean()
    low = bottom_25[feature_name].mean()

    st.subheader(f"📊 Why {label} matters")

    st.write(f"Top 10% use {label}: {high*100:.1f}%")
    st.write(f"Bottom 25% use {label}: {low*100:.1f}%")

    fig, ax = plt.subplots()
    ax.bar(["Top 10%", "Bottom 25%"], [high, low])
    ax.set_ylabel("Usage Rate")

    st.pyplot(fig)

#-------------------------------------------------------

title = st.text_input("Enter your video title:")

if st.button("Analyze"):
    if title == "":
        st.write("Please enter a title")
    else:
        score, suggestions, breakdown = analyze_title(title, feature_diff, optimal_length, top_10)

        # -------------------------------
        # SCORE
        # -------------------------------
        st.subheader(f"Score: {score}/100")
        st.progress(score / 100)

        if score > 75:
            st.success("Strong title — high potential")
        elif score > 50:
            st.warning("Decent — can improve")
        else:
            st.error("Weak title")

        st.divider()

        # -------------------------------
        # SUGGESTIONS + PROOF
        # -------------------------------
        features = get_title_features(title)

        st.subheader("How to Improve")

        st.subheader("Punctuation vs Performance")

        # Calculate proportions
        punc_top = top_10["has_punctuation"].mean()
        punc_bottom = bottom_25["has_punctuation"].mean()

        # Show numbers
        st.write(f"Top 10% use punctuation: {punc_top*100:.1f}%")
        st.write(f"Bottom 25% use punctuation: {punc_bottom*100:.1f}%")

        # Bar chart
        fig, ax = plt.subplots()

        ax.bar(
            ["Top 10%", "Bottom 25%"],
            [punc_top, punc_bottom]
        )

        ax.set_ylabel("Proportion using punctuation")

        st.pyplot(fig)

        # 🔢 NUMBER
        if not features["has_number"] and feature_diff["has_number"] > 0:
            st.write("- Consider adding a number (e.g. '10 tips')")

            show_comparison("has_number", "numbers", top_10, bottom_25)

        # CAPS
        caps_user = features["caps_ratio"]
        caps_high = top_10["caps_ratio"].mean()
        caps_low = bottom_25["caps_ratio"].mean()

        if caps_user < caps_high:
            st.write("- Add emphasis using capital letters")

            st.subheader("Why capitalization matters")

            st.write(f"Top 10% titles: {caps_high*100:.1f}% caps")
            st.write(f"Bottom 25% titles: {caps_low*100:.1f}%")

            fig, ax = plt.subplots()
            ax.bar(["Top 10%", "Bottom 25%", "Your Title"], [caps_high, caps_low, caps_user])
            ax.set_ylabel("Caps Ratio")

            st.pyplot(fig)
        
        st.subheader("📏 Title Length Insight")

        length = len(title)
        optimal = optimal_length

        st.write(f"Your title length: {length} characters")
        st.write(f"Typical top-performing titles: ~{optimal:.0f} characters")

        if length < 20:
            st.warning("Your title is quite short — most high-performing videos use more descriptive titles")
        elif length > 90:
            st.warning("Your title is very long — extremely long titles are less common")
        else:
            st.info("Title length is within a typical range — but remember it’s not a major factor in performance")
        
        fig, ax = plt.subplots()

        ax.hist(top_10["title_length"], bins=30, alpha=0.6, label="Top 10%", density=True)
        ax.hist(bottom_25["title_length"], bins=30, alpha=0.6, label="Bottom 25%", density=True)

        ax.axvline(length, color="red", linestyle="--", label="Your Title")

        ax.set_xlabel("Title Length")
        ax.set_ylabel("Density")
        ax.legend()

        st.pyplot(fig)


#-------------------------------------------------------

