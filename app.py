import streamlit as st
import pandas as pd
import os
import hashlib
from datetime import datetime

# --- إعدادات الهوية والألوان ---
st.set_page_config(page_title="Creative Brains System", layout="wide")

# تصميم الواجهة بألوان اللوجو (كحلي وسماوي)
st.markdown("""
    <style>
    .main { background-color: #f8f9fa; }
    .stButton>button { background-color: #003049; color: white; border-radius: 8px; width: 100%; font-weight: bold; }
    h1, h2, h3 { color: #003049; text-align: right; direction: rtl; }
    p, label, .stSelectbox, .stTextInput { text-align: right; direction: rtl; color: #003049; font-weight: bold; }
    .stTabs [data-baseweb="tab-list"] { direction: rtl; }
    .stAlert { direction: rtl; }
    </style>
    """, unsafe_allow_html=True)

# --- إدارة قواعد البيانات (CSV) ---
FILES = ['users_db.csv', 'teachers_db.csv', 'students_db.csv', 'attendance_db.csv', 'room_bookings_db.csv']

def load_db(file_name):
    if os.path.exists(file_name):
        df = pd.read_csv(file_name)
        if 'start_time' in df.columns:
            df['start_time'] = pd.to_datetime(df['start_time'])
            df['end_time'] = pd.to_datetime(df['end_time'])
        return df
    return pd.DataFrame()

def save_db(df, file_name):
    df.to_csv(file_name, index=False, encoding='utf-8-sig')

def hash_password(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

# --- نظام الدخول ---
users_df = load_db('users_db.csv')
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False

if users_df.empty:
    st.warning("⚠️ إعداد النظام: سجل حساب المدير أولاً")
    u_admin = st.text_input("اسم مستخدم المدير")
    p_admin = st.text_input("كلمة المرور", type="password")
    if st.button("تأكيد حساب المدير"):
        save_db(pd.DataFrame([{'username': u_admin, 'password': hash_password(p_admin), 'role': 'مدير'}]), 'users_db.csv')
        st.rerun()
    st.stop()

if not st.session_state.logged_in:
    col1, col2, col3 = st.columns([1,1.5,1])
    with col2:
        st.subheader("Creative Brains - دخول")
        u_in = st.text_input("اسم المستخدم")
        p_in = st.text_input("كلمة المرور", type="password")
        if st.button("دخول"):
            user_rec = users_df[(users_df['username'] == u_in) & (users_df['password'] == hash_password(p_in))]
            if not user_rec.empty:
                st.session_state.logged_in, st.session_state.role, st.session_state.username = True, user_rec.iloc[0]['role'], u_in
                st.rerun()
            else: st.error("خطأ في البيانات")
    st.stop()

# --- القائمة الجانبية ---
st.sidebar.title("Creative Brains")
menu = ["الرئيسية", "إدارة المدرسين", "تسجيل (طلاب/ورش/كورسات)", "حجز القاعات", "سجل الحضور", "التقارير"]
if st.session_state.role == "مدير": menu.append("إدارة الموظفين")
choice = st.sidebar.radio("القائمة", menu)

# --- 1. إدارة المدرسين ---
if choice == "إدارة المدرسين":
    st.header("👨‍🏫 إدارة المدرسين")
    df_t = load_db('teachers_db.csv')
    with st.expander("➕ إضافة مدرس"):
        c1, c2 = st.columns(2)
        with c1:
            name = st.text_input("اسم المدرس")
            ph = st.text_input("الموبايل")
            subj = st.selectbox("المادة", ["عربي", "إنجليزي", "علوم", "رياضيات", "ألماني", "فرنساوي", "دراسات", "اكتشف"])
        with c2:
            levels = st.multiselect("المراحل", ["تأسيس kg1", "تأسيس kg2", "ابتدائي (1-3)", "ابتدائي (4-6)", "إعدادي"])
            max_cap = st.number_input("العدد الأقصى للحصة", min_value=1, value=15)
            prices = {lvl: st.number_input(f"سعر {lvl}", min_value=0) for lvl in levels}
            ratio = st.slider("نسبة المدرس (%)", 0, 100, 70)
        if st.button("حفظ المدرس"):
            new_t = pd.DataFrame([{'اسم': name, 'هاتف': ph, 'المادة': subj, 'المراحل': str(levels), 'الأسعار': str(prices), 'النسبة': ratio, 'السعة': max_cap}])
            save_db(pd.concat([df_t, new_t]), 'teachers_db.csv')
            st.success("تم الحفظ")

# --- 2. تسجيل الطلاب والخدمات ---
elif choice == "تسجيل (طلاب/ورش/كورسات)":
    st.header("📝 تسجيل جديد")
    t1, t2, t3 = st.tabs(["🎓 دروس", "🎨 ورشة", "📚 كورس"])
    df_s = load_db('students_db.csv')
    df_t = load_db('teachers_db.csv')

    with t1:
        with st.form("f_std"):
            s_name = st.text_input("اسم الطالب")
            s_lvl = st.selectbox("المرحلة", ["تأسيس kg1", "تأسيس kg2", "ابتدائي (1-3)", "ابتدائي (4-6)", "إعدادي"])
            f_t = df_t[df_t['المراحل'].str.contains(s_lvl, na=False)]['اسم'].tolist() if not df_t.empty else []
            s_t = st.selectbox("المدرس المناسب", f_t)
            if st.form_submit_button("تسجيل طالب"):
                # فحص السعة
                current = len(df_s[df_s['المسؤول'] == s_t])
                limit = df_t[df_t['اسم'] == s_t]['السعة'].values[0] if not df_t.empty else 100
                if current >= limit: st.error("⚠️ تجاوزت العدد المسموح!")
                else:
                    new_s = pd.DataFrame([{'كود': f"CB-{len(df_s)+101}", 'الاسم': s_name, 'النوع': 'دروس', 'المرحلة': s_lvl, 'المسؤول': s_t}])
                    save_db(pd.concat([df_s, new_s]), 'students_db.csv')
                    st.success("تم التسجيل")

# --- 3. حجز القاعات (منع التداخل) ---
elif choice == "حجز القاعات":
    st.header("🏢 حجز القاعات")
    df_b = load_db('room_bookings_db.csv')
    with st.expander("حجز قاعة"):
        room = st.selectbox("القاعة", ["قاعة 1", "قاعة 2"])
        d = st.date_input("التاريخ")
        t1 = st.time_input("من الساعة")
        t2 = st.time_input("إلى الساعة")
        if st.button("تأكيد"):
            start, end = datetime.combine(d, t1), datetime.combine(d, t2)
            conflict = False
            if not df_b.empty:
                for _, row in df_b[df_b['room'] == room].iterrows():
                    if (start < pd.to_datetime(row['end_time'])) and (end > pd.to_datetime(row['start_time'])):
                        conflict = True; break
            if conflict: st.error("❌ تداخل في المواعيد!")
            else:
                save_db(pd.concat([df_b, pd.DataFrame([{'room': room, 'start_time': start, 'end_time': end}])]), 'room_bookings_db.csv')
                st.success("تم الحجز")

# (باقي الأقسام: الحضور، التقارير تتبع نفس المنطق)
st.sidebar.info("Creative Brains Center\n01091225130")