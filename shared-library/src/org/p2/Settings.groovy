package org.p2

/**
 * Constants of the Project 2 shared library: MLflow aliases (slides 3-5 of the assignment)
 * and the rule which pipeline belongs to which branch / tag.
 */
class Settings implements Serializable {
    static final String ALIAS_DEV        = 'Challenger'
    static final String ALIAS_PRE_TEST   = 'Challenger-pre-test'
    static final String ALIAS_POST_TEST  = 'Challenger-post-test'
    static final String ALIAS_PROD       = 'Champion'
    static final String DATASETS         = 'all'          // heart + boston
    static final String RELEASE_TAG      = /release-.+/

    /** dev branch -> dev, main branch -> preprod, release-* tag -> prod, anything else -> null */
    static String pipelineFor(String branch, String tag) {
        if (tag && tag ==~ RELEASE_TAG) { return 'prod' }
        if (branch == 'main') { return 'preprod' }
        if (branch == 'dev') { return 'dev' }
        return null
    }
}
