/**
 * Removes the results of the previous build of this branch (the workspace is reused), so every
 * stage, the archived artifacts and the failure e-mail only show values of the current build.
 */
def call() {
    sh 'rm -rf work/state work/logs && mkdir -p work/state work/logs'
}
