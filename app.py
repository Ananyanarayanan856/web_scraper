import streamlit as st
import os
import json
import time
from bs4 import BeautifulSoup
from fpdf import FPDF
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# Streamlit UI setup
st.set_page_config(page_title="eCourts Cause List JSON + PDF Downloader", layout="centered")
st.title("🏛️ eCourts Cause List Downloader")

EC_URL = "https://services.ecourts.gov.in/ecourtindia_v6/?p=cause_list/"
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

if "driver" not in st.session_state:
    st.session_state.driver = None

# start browser
def start_browser():
    options = webdriver.ChromeOptions()
    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
    driver.maximize_window()
    driver.get(EC_URL)
    return driver

# open site button
if st.button("🌐 Open eCourts Site (solve CAPTCHA manually)"):
    st.session_state.driver = start_browser()
    st.info("Browser opened. Please solve CAPTCHA and display the cause list table for a specific court and date.")
    st.success("Once the table appears, come back and click 'Extract & Save Cause List' below.")

# function to scrape table data
def extract_cause_list_data(driver):
    html = driver.page_source
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table")

    if not table:
        return None

    headers = [th.get_text(strip=True) for th in table.find_all("th")]
    data = []
    for tr in table.find_all("tr")[1:]:
        tds = [td.get_text(strip=True) for td in tr.find_all("td")]
        if len(tds) == len(headers):
            data.append(dict(zip(headers, tds)))
    return data

# function to save JSON + PDF
def save_files(data):
    json_path = os.path.join(DOWNLOAD_DIR, "cause_list.json")
    pdf_path = os.path.join(DOWNLOAD_DIR, "cause_list.pdf")

    # save JSON
    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(data, jf, indent=4, ensure_ascii=False)

    # generate PDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, "eCourts Cause List Data", ln=True, align="C")
    pdf.ln(5)
    for case in data:
        for key, value in case.items():
            pdf.multi_cell(0, 8, f"{key}: {value}")
        pdf.ln(4)
        pdf.cell(0, 0, "-" * 80, ln=True)
        pdf.ln(4)

    pdf.output(pdf_path)
    return json_path, pdf_path

# extract and save button
if st.button("📄 Extract & Save Cause List"):
    driver = st.session_state.driver
    if not driver:
        st.error("Browser not open. Click 'Open eCourts Site' first.")
    else:
        st.info("Extracting data from the currently visible table...")
        time.sleep(2)
        data = extract_cause_list_data(driver)
        if not data:
            st.warning("No table data found. Please ensure the cause list is visible on the page.")
        else:
            json_file, pdf_file = save_files(data)
            st.success(f"Extracted {len(data)} case entries!")
            with open(json_file, "rb") as jf:
                st.download_button("📥 Download JSON", jf, file_name="cause_list.json")
            with open(pdf_file, "rb") as pf:
                st.download_button("📄 Download PDF", pf, file_name="cause_list.pdf")

# close browser
if st.button("❌ Close Browser"):
    if st.session_state.driver:
        st.session_state.driver.quit()
        st.session_state.driver = None
        st.success("Browser closed successfully.")
