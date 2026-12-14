# Jenkins LTS + Python virtual environment with MLflow / scikit-learn for the pipeline steps.
# Plugins and the whole configuration (shared library, multibranch job, e-mail) are code:
#   plugins.txt  -> installed at build time
#   casc.yaml    -> Jenkins Configuration as Code, read at every start
FROM jenkins/jenkins:lts

USER root
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-venv \
 && rm -rf /var/lib/apt/lists/*
COPY jenkins/requirements-agent.txt /tmp/requirements-agent.txt
RUN python3 -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements-agent.txt
ENV PATH="/opt/venv/bin:${PATH}"

USER jenkins
COPY jenkins/plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt
COPY jenkins/casc.yaml /usr/share/jenkins/ref/casc.yaml
# no setup wizard (configuration comes from casc.yaml), small heap for the 8 GB laptop
ENV JAVA_OPTS="-Xmx512m -Djenkins.install.runSetupWizard=false" \
    CASC_JENKINS_CONFIG=/usr/share/jenkins/ref/casc.yaml
