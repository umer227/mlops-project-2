import org.p2.Settings

/**
 * PRE-PROD pipeline (slide 4) - runs when dev is merged into the branch "main".
 *   Load the model (Challenger alias) -> Log and Register the model, alias 'Challenger-pre-test'
 *   -> Model Deploy (mlflow) -> Model Test
 *     success -> Update alias of model: 'Challenger-post-test'
 *     failed  -> Notify through Email
 */
def call(Map cfg = [:]) {
    String ds = Settings.DATASETS
    String promote = "promote.py --dataset ${ds} --env preprod " +
                     "--from-alias ${Settings.ALIAS_DEV} --to-alias ${Settings.ALIAS_PRE_TEST}"
    pipeline {
        agent any
        options {
            timestamps()
            disableConcurrentBuilds()
            buildDiscarder(logRotator(numToKeepStr: '15'))
            timeout(time: 45, unit: 'MINUTES')
        }
        stages {
            stage('Load the model (Challenger alias)') {
                steps {
                    resetWork()
                    runPy "${promote} --step load"
                }
            }
            stage('Log and Register the model (alias Challenger-pre-test)') {
                steps { runPy promote }
            }
            stage('Model Deploy (mlflow)') {
                steps { runPy "deploy.py --dataset ${ds} --env preprod" }
            }
            stage('Model Test') {
                steps {
                    runPy "ingest.py --dataset ${ds}"        // the same hold-out test set as in dev
                    runPy "model_test.py --dataset ${ds} --env preprod"
                }
                post { failure { notifyEmail(pipeline: 'preprod', stage: 'Model Test') } }
            }
            stage('Update alias of model (Challenger-post-test)') {
                steps {
                    runPy "set_alias.py --dataset ${ds} --env preprod " +
                          "--from-alias ${Settings.ALIAS_PRE_TEST} --to-alias ${Settings.ALIAS_POST_TEST}"
                }
            }
        }
        post {
            always {
                runPy "undeploy.py --dataset ${ds} --env preprod"
                archiveArtifacts(artifacts: 'work/state/*.json, work/logs/*.log', allowEmptyArchive: true)
            }
            failure { notifyEmail(pipeline: 'preprod') }
            success { echo "PRE-PROD pipeline finished: tested model has alias '${Settings.ALIAS_POST_TEST}'" }
        }
    }
}
