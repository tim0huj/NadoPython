# Video OCR Extractor

Copy of [jessk4/video-ocr-extractor](https://github.com/jessk4/video-ocr-extractor)'s `app.py`, adapted here to raise the video upload size limit.

## Change

Streamlit defaults `server.maxUploadSize` to 200 MB. `.streamlit/config.toml` sets it to
`10240` (10 GB) so larger source videos can be uploaded through `st.file_uploader`.

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```
