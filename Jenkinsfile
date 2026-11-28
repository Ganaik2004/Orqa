pipeline {
    agent any 
    options {
        skipDefaultCheckout(true)
        timestamps()
        disableConcurrentBuilds()
        timeout(time: 15 , unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }
    environment {
        VENV = "${WORKSPACE}/.venv"
        DEPLOY_ROOT =  '/opt/cicd-demo/python'
        ORQA_HOME = "${WORKSPACE}/.orqa-test-home"
        PIP_DISABLE_PIP_VERSION_CHECK = "1"

    }
    stages {
        stage("Checkout") {
            steps {
                checkout scm
                sh 'git log -1 --oneline'
            }
        }

        stage('Environment') {
            steps {
                sh '''
                python3 --version
                python3 -c "import sys; assert sys.version_info >= (3,11) , 'Python 3.11+ required'"
                python3 -c "import ensurepip , venv"
                git --version
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                retry(2) {
                    sh '''
                    rm -rf "$VENV"
                    python3 -m venv "$VENV"
                    "$VENV/bin/pip" install -c constraints.txt -e ".[dev]"
                    "$VENV/bin/pip" check
                    "$VENV/bin/pip" list
                    '''
                }
            }
        }

        stage('Lint') {
            steps {
                sh '"$VENV/bin/ruff" check src tests'
            }
        }

        stage("Tests") {
            steps {
                sh '''
                rm -rf reports "$ORQA_HOME" .coverage
                mkdir -p reports
                "$VENV/bin/pytest" -q --junitxml=reports/junit.xml --cov=orqa --cov-report=term --cov-report=xml:reports/coverage.xml
                '''
            }
            post {
                always {
                    junit testResults: 'reports/junit.xml', allowEmptyResults: true
                
                }
            }
        }

        stage("Build") {
            steps {
                sh '''
                rm -rf dist build
                "$VENV/bin/python" -m build --wheel
                ls -l dist
                test "$(ls dist/*.whl | wc -l)" -eq 1
                '''
            }
        }
        stage("Package Artifact") {
            steps {
                sh '''
                rm -rf artifacts
                mkdir -p artifacts
                cp dist/*.whl artifacts/
                {
                    echo "build_number=$BUILD_NUMBER"
                    echo "commit=$(git rev-parse HEAD)"
                    echo "branch=$BRANCH_NAME"
                    echo "built_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
                    echo "sha256=$(sha256sum artifacts/*.whl | cut -d' ' -f1)"
                } > artifacts/BUILD_INFO.txt
                cat artifacts/BUILD_INFO.txt
                '''
                archiveArtifacts artifacts: 'artifacts/*', fingerprint: true, onlyIfSuccessful: true
            }
        }

        stage('Deploy') {
            when { branch 'main' }
            steps {
                sh 'echo "PLACEHOLDER: would deploy build $BUILD_NUMBER from $BRANCH_NAME"'
            }
        }
        
        stage('Smoke Test') {
            when { branch 'main' }
            steps {
                sh 'echo "PLACEHOLDER: would smoke test the deployed app"'
            }
        }

    }
    post {
        success { echo "Build OK on branch ${env.BRANCH_NAME}" }
        failure { echo "Build FAILED on branch ${env.BRANCH_NAME}" }
    
    }
}