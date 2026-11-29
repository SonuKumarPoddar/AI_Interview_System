import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path

st.set_page_config(page_title="HireLens Component Test")

st.title("HireLens Component Diagnostic")

component_path = Path(__file__).parent / "hirelens_camera_component"

CAMERA_COMPONENT = components.declare_component(
    "hirelens_camera_test",
    path=str(component_path)
)

result = CAMERA_COMPONENT(key="camera_test")

st.write("Component result:", result)