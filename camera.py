import streamlit as st


def camera_preview():

    st.subheader("Camera Preview")

    camera_image = st.camera_input(
        "Capture a camera image"
    )

    return camera_image