/**
 * Runs one of the project's Python scripts (src/<script>) with the Python virtual environment
 * of the Jenkins image. All stages exchange their results through ${WORKSPACE}/work.
 *
 *   runPy 'train.py --dataset all --env dev'
 */
def call(String scriptAndArgs) {
    String python = env.P2_PYTHON ?: '/opt/venv/bin/python'
    withEnv(["P2_WORK_DIR=${env.WORKSPACE}/work", 'PYTHONUNBUFFERED=1', 'MLFLOW_DISABLE_AGENT_HINT=1']) {
        sh "${python} src/${scriptAndArgs}"
    }
}
