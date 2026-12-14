import org.p2.Settings

/**
 * DEV pipeline (slide 3) - runs on every push to the branch "dev".
 *   Data Ingest -> Model Train -> Model Deploy (mlflow) -> Model Test
 *     success -> Save model in registry (mlflow), alias 'Challenger'
 *     failed  -> Notify through Email
 */
def call(Map cfg = [:]) {
    pipeline {
        agent any
        options {
            timestamps()
            disableConcurrentBuilds()
            buildDiscarder(logRotator(numToKeepStr: '15'))
            timeout(time: 45, unit: 'MINUTES')
        }
        stages {
            stage('Data Ingest') {
                steps {
                    resetWork()
                    runPy "ingest.py --dataset ${Settings.DATASETS}"
                }
            }
            stage('Model Train') {
                steps { runPy "train.py --dataset ${Settings.DATASETS} --env dev" }
            }
            stage('Model Deploy (mlflow)') {
                steps { runPy "deploy.py --dataset ${Settings.DATASETS} --env dev" }
            }
            stage('Model Test') {
                steps { runPy "model_test.py --dataset ${Settings.DATASETS} --env dev" }
                post { failure { notifyEmail(pipeline: 'dev', stage: 'Model Test') } }
            }
            stage('Save model in registry (alias Challenger)') {
                steps { runPy "register.py --dataset ${Settings.DATASETS} --env dev" }
            }
        }
        post {
            always {
                runPy "undeploy.py --dataset ${Settings.DATASETS} --env dev"
                archiveArtifacts(artifacts: 'work/state/*.json, work/logs/*.log', allowEmptyArchive: true)
            }
            failure { notifyEmail(pipeline: 'dev') }
            success { echo "DEV pipeline finished: models registered with alias '${Settings.ALIAS_DEV}'" }
        }
    }
}
