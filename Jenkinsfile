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
                          set -x

            echo "Testing detect-secrets-hook:"
            "$VENV/bin/detect-secrets-hook" --help

            echo "Testing git tracked files:"
            git ls-files

            echo "Running secret scan:"
            git ls-files -z | xargs -0 "$VENV/bin/detect-secrets-hook" --baseline .secrets.baseline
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