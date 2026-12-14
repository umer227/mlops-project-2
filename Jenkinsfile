// The same Jenkinsfile is used by every branch and tag of the multibranch job.
// It loads the Jenkins Shared Library "p2-shared-lib" (folder shared-library/ of this repository)
// in the same version as the code being built, and the library decides which pipeline runs:
//   branch dev -> dev pipeline, branch main -> pre-prod pipeline, tag release-* -> prod pipeline.
library "p2-shared-lib@${env.BRANCH_NAME}"

mlopsPipeline()
