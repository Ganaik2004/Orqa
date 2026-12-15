pipeline {
    agent any

    options {
        skipDefaultCheckout(true)
        timestamps()
        disableConcurrentBuilds()
        timeout(time : 15 , unit : "MINUTES")
    }

    environment {
        VENV = "${WORKSPACE}/.venv"
        ORQA_HOME = "${WORKSPACE}/.orqa-test-home"
        PIP_DISABLE_PIP_VERSION_CHECK = '1'
        PIP_RETRIES = '3'
        PIP_TIMEOUT = '30'
    }

    stages {
        stage("Checkout") {
            steps {
                checkout scm
            }
        }

        stage("Environment") {
            steps {
                sh '''
                    whoami 
                    pwd
                    python3 --version
                    git --version
                    bash scripts/check_python.sh
                    '''
            }
        }

        stage("Install Dependencies") {
            steps {
                retry(2) {
                    sh '''
                        : "$VENV:?VENV is not set"
                        rm -rf "$VENV"
                        python3 -m venv "$VENV"
                        "$VENV/bin/pip" install -c constraints.txt -e ".[dev]"
                        "$VENV/bin/pip" check
                        '''
                }
            }
        }

        stage("Lint") {
            steps {
                sh '"$VENV/bin/ruff" check src tests'
            }
        }

        stage("Secret Scan") {
            steps {
                sh '''
                          echo "VENV path: $VENV"

            echo "Checking detect-secrets package:"
            "$VENV/bin/pip" show detect-secrets

            echo "Checking available executables:"
            ls -l "$VENV/bin/"*detect*

            echo "Checking xargs:"
            command -v xargs

            echo "Checking git:"
            command -v git
                   '''
            }
        }

        stage("Tests") {
            steps {
                sh '''
                    rm -rf reports
                    mkdir -p reports
                    "$VENV/bin/pytest" \
                      --junitxml=reports/junit.xml \
                      --cov=orqa \
                      --cov-report=xml:reports/coverage.xml \
                      --cov-report=term \
                      --cov-fail-under=80
                   '''
            }

            post {
                always {
                    junit testResults : "reports/junit.xml"
                }
            }
        }
    }

    post {
        success {echo "SETUP STAGES PASSED"}
        unsuccessful { echo "SETUP STAGES DID NOT PASS"}
    }
}