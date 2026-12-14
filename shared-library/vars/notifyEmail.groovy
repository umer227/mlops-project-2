/**
 * "Notify through Email" box of the diagrams: sends a failure e-mail with the build details
 * and the model test results (Mailer plugin, SMTP server configured in casc.yaml).
 *
 *   notifyEmail(pipeline: 'dev', stage: 'Model Test')
 */
def call(Map args = [:]) {
    if (env.P2_EMAIL_SENT == 'true') { return }          // only one e-mail per build
    String to = args.to ?: (env.P2_NOTIFY_EMAIL ?: 'mlops-team@mlops.local')
    String pipelineName = args.pipeline ?: 'unknown'
    String stageName = args.stage ?: (env.STAGE_NAME ?: 'unknown')
    String python = env.P2_PYTHON ?: '/opt/venv/bin/python'
    String results = sh(returnStdout: true, script: "P2_WORK_DIR=work ${python} src/report_state.py --env ${pipelineName} || true").trim()
    String body = """\
The ${pipelineName.toUpperCase()} pipeline FAILED.

Job:            ${env.JOB_NAME}
Build:          #${env.BUILD_NUMBER}
Branch / tag:   ${env.BRANCH_NAME}
Commit:         ${env.GIT_COMMIT ?: '-'}
Failed stage:   ${stageName}
Console log:    ${env.BUILD_URL}console
MLflow:         http://127.0.0.1:5002

The model was NOT registered / promoted.

Model test results of this build:
${results ?: '(none)'}

-- Jenkins (p2-jenkins), shared library p2-shared-lib
"""
    mail(to: to,
         subject: "[P2 ${pipelineName}] FAILED: ${env.JOB_NAME} #${env.BUILD_NUMBER} - stage '${stageName}'",
         body: body)
    env.P2_EMAIL_SENT = 'true'
    echo "Failure e-mail sent to ${to}"
}
