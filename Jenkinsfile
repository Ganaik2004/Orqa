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
    }
    post {
        success { echo "Build OK on branch ${env.BRANCH_NAME}" }
        failure { echo "Build FAILED on branch ${env.BRANCH_NAME}" }
    
    }
}