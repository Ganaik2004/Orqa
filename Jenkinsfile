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

        stage('Demo: how sh works') {
            steps {
                sh 'readlink -f /bin/sh'
                sh 'cd /tmp && pwd'
                sh 'pwd'
                sh 'export MY_VAR=hello'
                sh 'echo "MY_VAR is [$MY_VAR]"'
                sh 'echo "VENV=$VENV"'
                sh 'echo "ORQA_HOME=$ORQA_HOME"'
                sh 'false | cat; echo "failure inside the pipe was hidden"'
                sh 'echo "Shell filled: $BUILD_NUMBER"'
                sh "echo \"Groovy filled: ${env.BUILD_NUMBER}\""
                sh 'sleep 0'
            }
        }
    }
    post {
        success { echo "Build OK on branch ${env.BRANCH_NAME}" }
        failure { echo "Build FAILED on branch ${env.BRANCH_NAME}" }
    
    }
}