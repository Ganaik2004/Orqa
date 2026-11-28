pipeline {
    agent any 
    options {
        skipDefaultCheckout(true)
        timestamps()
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
    }
    post {
        success { echo "Build OK on branch ${env.BRANCH_NAME}" }
        failure { echo "Build FAILED on branch ${env.BRANCH_NAME}" }
    
    }
}