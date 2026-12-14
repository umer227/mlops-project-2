# MLOps Project 2 – MLOps Deployment (Jenkins multibranch + MLflow)

M. Umer (SAP ID 70154603) – The University of Lahore – MLOps.

Branch strategy of this repository:

| Git event | Jenkins pipeline |
|---|---|
| push to `dev` | dev pipeline |
| merge into `main` | pre-prod pipeline |
| tag `release-*` | prod pipeline |

The code arrives on `main` through a merge from `dev`.
