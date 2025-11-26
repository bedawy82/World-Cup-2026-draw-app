# app_final.py
import streamlit as st
import random, time, copy
import pandas as pd

st.set_page_config(page_title="World Cup 2026 Draw", layout="wide")

# ---------------------------
# بيانات المنتخبات
# ---------------------------
POTS = {
    1: [
        {"name":"Canada","confed":"CONCACAF","is_host":True,"host_group":2},
        {"name":"Mexico","confed":"CONCACAF","is_host":True,"host_group":1},
        {"name":"United States","confed":"CONCACAF","is_host":True,"host_group":4},
        {"name":"Spain","confed":"UEFA"},
        {"name":"Argentina","confed":"CONMEBOL"},
        {"name":"France","confed":"UEFA"},
        {"name":"England","confed":"UEFA"},
        {"name":"Brazil","confed":"CONMEBOL"},
        {"name":"Portugal","confed":"UEFA"},
        {"name":"Netherlands","confed":"UEFA"},
        {"name":"Belgium","confed":"UEFA"},
        {"name":"Germany","confed":"UEFA"}
    ],
    2: [
        {"name":"Croatia","confed":"UEFA"},
        {"name":"Morocco","confed":"CAF"},
        {"name":"Colombia","confed":"CONMEBOL"},
        {"name":"Uruguay","confed":"CONMEBOL"},
        {"name":"Switzerland","confed":"UEFA"},
        {"name":"Japan","confed":"AFC"},
        {"name":"Senegal","confed":"CAF"},
        {"name":"Iran","confed":"AFC"},
        {"name":"Korea Republic","confed":"AFC"},
        {"name":"Ecuador","confed":"CONMEBOL"},
        {"name":"Austria","confed":"UEFA"},
        {"name":"Australia","confed":"AFC"}
    ],
    3: [
        {"name":"Norway","confed":"UEFA"},
        {"name":"Panama","confed":"CONCACAF"},
        {"name":"Egypt","confed":"CAF"},
        {"name":"Algeria","confed":"CAF"},
        {"name":"Scotland","confed":"UEFA"},
        {"name":"Paraguay","confed":"CONMEBOL"},
        {"name":"Tunisia","confed":"CAF"},
        {"name":"Ivory Coast","confed":"CAF"},
        {"name":"Uzbekistan","confed":"AFC"},
        {"name":"Qatar","confed":"AFC"},
        {"name":"Saudi Arabia","confed":"AFC"},
        {"name":"South Africa","confed":"CAF"}
    ],
    4: [
        {"name":"Jordan","confed":"AFC"},
        {"name":"Cape Verde","confed":"CAF"},
        {"name":"Ghana","confed":"CAF"},
        {"name":"Curacao","confed":"CONCACAF"},
        {"name":"Haiti","confed":"CONCACAF"},
        {"name":"New Zealand","confed":"OFC"},
        {"name":"UEFA_Playoff_A","confed":"UEFA","playoff_path":"EU"},
        {"name":"UEFA_Playoff_B","confed":"UEFA","playoff_path":"EU"},
        {"name":"UEFA_Playoff_C","confed":"UEFA","playoff_path":"EU"},
        {"name":"UEFA_Playoff_D","confed":"UEFA","playoff_path":"EU"},
        {"name":"Global_Playoff_A","confed":"TBD","playoff_path":"GLOBAL"},
        {"name":"Global_Playoff_B","confed":"TBD","playoff_path":"GLOBAL"},
    ]
}

# ---------------------------
# إعدادات عامة وقيود
# ---------------------------
GROUP_COUNT = 12
GROUPS = list(range(1, GROUP_COUNT+1))
MAX_ATTEMPTS = 3000
DIFFERENT_HALF_PAIRS = [("Spain","Argentina"), ("France","England")]

def in_same_half(g1, g2):
    return (1 <= g1 <= 6 and 1 <= g2 <= 6) or (7 <= g1 <= 12 and 7 <= g2 <= 12)

# ---------------------------
# Sidebar - ألوان رسمية
# ---------------------------
st.sidebar.title("خيارات العرض / الألوان")
default_palette = [
    "#0066CC", "#0088FF", "#00B3FF", "#00CCCC",
    "#00CC66", "#66CC00", "#CCCC00", "#FFCC00",
    "#FF9900", "#FF6633", "#FF4444", "#CC3366"
]
group_colors = {}
for i in range(1, 13):
    color = st.sidebar.color_picker(f"لون المجموعة {i}", default_palette[i-1])
    group_colors[i] = color

anim_speed = st.sidebar.slider("سرعة حركة السحب (أسرع أصغر)", min_value=0.01, max_value=0.2, value=0.06, step=0.01)
if st.sidebar.button("إعادة ضبط ألوان"):
    st.experimental_rerun()

# ---------------------------
# خوارزمية القرعة
# ---------------------------
def empty_groups():
    return {g: [] for g in GROUPS}

def count_confed_in_group(group_teams, confed):
    return sum(1 for t in group_teams if t.get("confed") == confed and confed != "TBD")

def confed_allowed(group_teams, team):
    confed = team.get("confed")
    if confed == "TBD":
        return True
    if confed == "UEFA":
        return count_confed_in_group(group_teams, "UEFA") < 2
    else:
        return count_confed_in_group(group_teams, confed) == 0

def validate_uefa_constraint(groups):
    for g, teams in groups.items():
        ucount = count_confed_in_group(teams, "UEFA")
        if ucount < 1 or ucount > 2:
            return False
    return True

def validate_different_half_pairs(groups):
    positions = {}
    for g, teams in groups.items():
        for t in teams:
            positions[t["name"]] = g
    for a,b in DIFFERENT_HALF_PAIRS:
        if a in positions and b in positions:
            if in_same_half(positions[a], positions[b]):
                return False
    return True

def validate_final_draw(groups):
    return validate_uefa_constraint(groups) and validate_different_half_pairs(groups)

def try_draw(pots_input):
    pots = copy.deepcopy(pots_input)
    groups = empty_groups()

    # وضع المضيفين أولاً
    pot1 = pots[1][:]
    random.shuffle(pot1)
    for t in pot1:
        if t.get("is_host"):
            g = t["host_group"]
            groups[g].append(t)

    # وضع بقية رؤوس المجموعات
    remaining_heads = [t for t in pot1 if not t.get("is_host")]
    empty_slots = [g for g in GROUPS if len(groups[g]) == 0]
    if len(remaining_heads) != len(empty_slots):
        return None
    random.shuffle(remaining_heads)
    for team, grp in zip(remaining_heads, empty_slots):
        groups[grp].append(team)

    if not validate_different_half_pairs(groups):
        return None

    # backtracking لوضع باقي الفرق
    def place_pot_teams(groups_state, teams_remaining):
        if not teams_remaining:
            return groups_state
        teams = teams_remaining[:]
        random.shuffle(teams)
        team = teams[0]
        rest = teams[1:]
        candidate_groups = []
        for g in GROUPS:
            if len(groups_state[g]) >= 4:
                continue
            if confed_allowed(groups_state[g], team):
                candidate_groups.append(g)
        random.shuffle(candidate_groups)
        for g in candidate_groups:
            new_groups = copy.deepcopy(groups_state)
            new_groups[g].append(team)
            result = place_pot_teams(new_groups, rest)
            if result is not None:
                return result
        return None

    res2 = place_pot_teams(groups, pots[2][:])
    if res2 is None:
        return None
    res3 = place_pot_teams(res2, pots[3][:])
    if res3 is None:
        return None
    res4 = place_pot_teams(res3, pots[4][:])
    if res4 is None:
        return None

    if not validate_final_draw(res4):
        return None

    return res4

def run_draw_until_success(pots_config, max_attempts=MAX_ATTEMPTS):
    for attempt in range(1, max_attempts+1):
        result = try_draw(pots_config)
        if result is not None:
            return result
    return None

# ---------------------------
# واجهة المستخدم
# ---------------------------
st.title("⚽ World Cup 2026 — Draw Simulator (Streamlit)")
st.markdown("واجهة ويب احترافية مع حركة سحب الكرات ونتائج قابلة للتصدير.")

cols = st.columns([2,1])
with cols[0]:
    if st.button("🔄 Generate Draw & Start Animated Draw"):
        with st.spinner("جاري محاولة توليد قرعة صالحة..."):
            final_draw = run_draw_until_success(POTS, max_attempts=1500)
        if final_draw is None:
            st.error("لم نتمكن من إيجاد قرعة صالحة ضمن المحاولات.")
            st.stop()

        # ---------------------------
        # إعداد placeholders للمجموعات
        # ---------------------------
        groups_result = {g: [] for g in GROUPS}
        grid_cols = st.columns(4)
        group_placeholders = {}
        idx = 0
        for g in GROUPS:
            col = grid_cols[idx % 4]
            with col:
                placeholder = st.empty()
                html = f"""
                <div style="border-radius:10px;padding:10px;margin:5px;background:{group_colors[g]}">
                  <h3 style='margin:0;padding:0;color:#000'>المجموعة {g}</h3>
                  <div style="min-height:120px;">
                    <p style="font-weight:bold;color:#000">-- فارغ --</p>
                  </div>
                </div>
                """
                placeholder.markdown(html, unsafe_allow_html=True)
                group_placeholders[g] = placeholder
            idx += 1

        # ---------------------------
        # Animation: وضع الفرق حسب final_draw
        # ---------------------------
        sample_names = [entry["name"] for potx in POTS.values() for entry in potx]
        for g in GROUPS:
            for team in final_draw[g]:
                ph = group_placeholders[g]
                # Animation rolling effect
                roll_duration = 1.2
                step_delay = anim_speed
                steps = max(6, int(roll_duration / step_delay))
                for s in range(steps):
                    display_name = random.choice(sample_names)
                    html_anim = f"""
                    <div style="border-radius:10px;padding:10px;margin:5px;background:{group_colors[g]}">
                      <h3 style='margin:0;padding:0;color:#000'>المجموعة {g}</h3>
                      <div style="display:flex;align-items:center;justify-content:center;height:110px;">
                        <div style="width:90px;height:90px;border-radius:50%;background:#fff;display:flex;align-items:center;justify-content:center;font-weight:bold;font-size:14px;">
                          {display_name}
                        </div>
                      </div>
                    </div>
                    """
                    ph.markdown(html_anim, unsafe_allow_html=True)
                    time.sleep(step_delay)

                # Final placement in the group
                groups_result[g].append(team["name"])
                final_html = f"""
                <div style="border-radius:10px;padding:10px;margin:5px;background:{group_colors[g]}">
                  <h3 style='margin:0;padding:0;color:#000'>المجموعة {g}</h3>
                  <div style="display:flex;flex-direction:column;gap:6px;">
                """
                for member in groups_result[g]:
                    final_html += f"<div style='background:#fff;padding:6px;border-radius:6px;font-weight:bold;color:#000'>{member}</div>"
                final_html += "</div></div>"
                ph.markdown(final_html, unsafe_allow_html=True)
                time.sleep(0.08)

        # ---------------------------
        # عرض النتيجة النهائية
        # ---------------------------
        st.success("📢 انتهت مراسم السحب! هذه هي المجموعات النهائية:")
        rows = []
        for g in sorted(groups_result.keys()):
            for pos, team in enumerate(groups_result[g], start=1):
                rows.append({"Group":g, "Position":pos, "Team":team})
        df = pd.DataFrame(rows)
        st.dataframe(df)

        csv = df.to_csv(index=False).encode('utf-8')
        st.download_button(label="⬇️ تحميل نتائج القرعة CSV", data=csv, file_name="worldcup_2026_draw.csv", mime="text/csv")

        # ---------------------------
        # مسار البطولة
        # ---------------------------
        st.markdown("### 🗺️ مسار البطولة")
        pairs = []
        group_keys = sorted(groups_result.keys())
        for i in range(0, 12, 2):
            g1 = group_keys[i]
            g2 = group_keys[i+1]
            st.markdown(f"- **{g1}**  ➜  **{g2}**")
            pairs.append((g1,g2))

        st.session_state['last_draw_df'] = df
        st.session_state['last_pairs'] = pairs

# ---------------------------
# عرض آخر قرعة محفوظة
# ---------------------------
if 'last_draw_df' in st.session_state:
    st.markdown("---")
    st.markdown("### آخر قرعة (محفوظة في الجلسة)")
    st.dataframe(st.session_state['last_draw_df'])
    if st.button("عرض مسار الجولة الأخيرة"):
        for g1,g2 in st.session_state['last_pairs']:
            st.write(f"{g1}  →  {g2}")

# ---------------------------
# Sidebar notes
# ---------------------------
st.sidebar.markdown("---")
st.sidebar.markdown("### ملاحظات مهمة")
st.sidebar.markdown("- الخوارزمية تولد قرعة صحيحة أولاً، ثم تعرض الأنيميشن.")
st.sidebar.markdown("- إذا كانت هناك فرق بـ confed = 'TBD' فضعها يدوياً قبل التشغيل.")
st.sidebar.markdown("- لتجربة أنيميشن أسرع: قلل قيمة 'سرعة حركة السحب'.")
