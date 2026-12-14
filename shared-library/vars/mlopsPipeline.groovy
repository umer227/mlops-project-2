import org.p2.Settings

/**
 * Entry point used by the Jenkinsfile on every branch and tag of the repository.
 * Chooses the pipeline that belongs to the branch / tag being built:
 *   dev           -> devPipeline()      (dev environment)
 *   main          -> preprodPipeline()  (pre-prod environment, triggered by a merge to main)
 *   release-* tag -> prodPipeline()     (prod environment)
 */
def call(Map cfg = [:]) {
    String which = Settings.pipelineFor(env.BRANCH_NAME, env.TAG_NAME)
    echo "Branch/tag '${env.BRANCH_NAME}' (tag: ${env.TAG_NAME ?: '-'}) -> ${which ?: 'no'} pipeline"
    switch (which) {
        case 'dev':     devPipeline(cfg);     break
        case 'preprod': preprodPipeline(cfg); break
        case 'prod':    prodPipeline(cfg);    break
        default:
            error("No pipeline for '${env.BRANCH_NAME}'. Allowed: branch dev, branch main, tag release-*")
    }
}
