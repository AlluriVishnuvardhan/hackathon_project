import streamlit as st
from agent import run_agent

st.set_page_config(page_title="AI Compliance Assistant", page_icon="⚖️", layout="centered")

st.title("⚖️ AI Compliance Assistant")
st.write("Welcome to the AI Compliance Assistant. This tool analyzes the latest RBI regulations and compares them to your company profile to generate a compliance report.")

st.markdown("---")

if st.button("Run Compliance Analysis", type="primary", use_container_width=True):
    with st.spinner("Analyzing regulations..."):
        try:
            report_text = run_agent()
            
            st.success("Analysis Complete!")
            
            if report_text.startswith("Error:"):
                st.error(report_text)
            else:
                st.markdown("---")
                
                # Format the text with Markdown headers for a clean layout, parsing out sections like Report, Risk, Actions
                formatted_text = report_text.replace("AI Compliance Report", "### 📄 AI Compliance Report")
                formatted_text = formatted_text.replace("New Regulation Detected:", "#### New Regulation Detected")
                formatted_text = formatted_text.replace("Affected Areas:", "#### Affected Areas")
                formatted_text = formatted_text.replace("Business Impact:", "#### Business Impact")
                formatted_text = formatted_text.replace("Risk Level:", "### ⚠️ Risk Level")
                formatted_text = formatted_text.replace("Recommended Actions:", "### 📋 Recommended Actions")
                formatted_text = formatted_text.replace("Conclusion:", "#### Conclusion")
                
                st.markdown(formatted_text)
                
        except Exception as e:
            st.error(f"An execution error occurred: {e}")
