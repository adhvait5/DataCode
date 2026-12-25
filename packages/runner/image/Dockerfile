FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 HOME=/tmp
COPY requirements.txt /requirements.txt
RUN python -m pip install --no-cache-dir --only-binary=:all: --require-hashes -r /requirements.txt && python -m pip check
WORKDIR /work
RUN mkdir data output && touch solution.py && python -c "import numpy, pandas, scipy, sklearn, xgboost"
COPY collect.py supervise.py /
USER 65532:65532
CMD ["sleep", "90"]
