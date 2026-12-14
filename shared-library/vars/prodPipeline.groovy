import org.p2.Settings

/**
 * PROD pipeline (slide 5) - runs when a release tag (release-*) is pushed.
 *   Load the model (Challenger-post-test alias) -> Log and Register the model, alias 'Champion'
 *   -> Model Deploy (mlflow): the Champion models keep running as REST APIs
 *      (heart disease on port 5210, Boston housing on port 5211, published on 127.0.0.1).
 */
def call(Map cfg = [:]) {
    String ds = Settings.DATASETS
    String promote = "promote.py --dataset ${ds} --env prod " +
                     "--from-alias ${Settings.ALIAS_POST_TEST} --to-alias ${Settings.ALIAS_PROD}"
    pipeline {
        agent any
        options {
            timestamps()
            disableConcurrentBuilds()
            buildDiscarder(logRotator(numToKeepStr: '15'))
            timeout(time: 30, unit: 'MINUTES')
        }
        stages {
            stage('Load the model (Challenger-post-test alias)') {
                steps {
                    resetWork()
                    runPy "${promote} --step load"
                }
            }
            stage('Log and Register the model (alias Champion)') {
                steps { runPy promote }
            }
            stage('Model Deploy (mlflow)') {
                steps {
                    // 0.0.0.0 inside the container; Docker publishes the ports on 127.0.0.1 only
                    runPy "deploy.py --dataset ${ds} --env prod --host 0.0.0.0"
                    sh '''
                        for port in 5210 5211; do
                          echo "port $port: /ping -> $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$port/ping), /version -> $(curl -s http://127.0.0.1:$port/version)"
                        done
                    '''
                }
            }
        }
        post {
            always { archiveArtifacts(artifacts: 'work/state/*.json, work/logs/*.log', allowEmptyArchive: true) }
            failure { notifyEmail(pipeline: 'prod') }
            success {
                echo "PROD pipeline finished: '${Settings.ALIAS_PROD}' models serving on http://127.0.0.1:5210 and :5211"
            }
        }
    }
}
