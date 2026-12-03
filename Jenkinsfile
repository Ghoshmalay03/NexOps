
pipeline {
    agent {
        label 'nexops-agent'
    }

    options {
        skipDefaultCheckout()
        disableConcurrentBuilds()
        timestamps()
    }

    parameters {
        booleanParam(
            name: 'DEPLOY',
            defaultValue: false,
            description: 'Deploy to Minikube after validation'
        )
    triggers {
        pollSCM('H/5 * * * *')
    }

        booleanParam(
            name: 'TEST_ROLLBACK',
            defaultValue: false,
            description: 'Simulate a failure to test automatic rollback'
        )
    }

    environment {
        DOCKER_HOST = 'unix:///run/user/1003/docker.sock'
        REGISTRY = '192.168.49.2:5000'
        KUBECONFIG = '/home/nexops-ci/.kube/config'
        NEXOPS_API_URL = 'http://192.168.49.2:30080'
    }

    stages {
        stage('GitHub Checkout') {
            steps {
                checkout scm

                script {
                    def commit = sh(
                        script: 'git rev-parse --short=12 HEAD',
                        returnStdout: true
                    ).trim()

                    env.IMAGE_TAG = "ci-${BUILD_NUMBER}-${commit}"
                }

                sh 'echo "Image tag: $IMAGE_TAG"'
            }
        }

        stage('Code Validation') {
            steps {
                sh '''
                    set -eu

                    python3 -m compileall -q services/api-service/app
                    python3 -m compileall -q services/worker-service/app

                    python3 -m py_compile scripts/ci-deploy.py

                    cd frontend
                    npm ci
                    npm audit --audit-level=high
                    npm run build
                '''
            }
        }

        stage('Docker Build') {
            steps {
                sh '''
                    set -eu

                    docker info --format '{{json .SecurityOptions}}' |
                        grep -q 'name=rootless'

                    docker build \
                        -t nexops-ci-api:$IMAGE_TAG \
                        services/api-service/

                    docker build \
                        -t nexops-ci-worker:$IMAGE_TAG \
                        services/worker-service/
                '''
            }
        }

        stage('Publish Images') {
            steps {
                sh '''
                    set -eu

                    curl -fsS --max-time 10 \
                        http://$REGISTRY/v2/

                    skopeo copy \
                        --src-daemon-host "$DOCKER_HOST" \
                        --dest-tls-verify=false \
                        docker-daemon:nexops-ci-api:$IMAGE_TAG \
                        docker://$REGISTRY/nexops-api:$IMAGE_TAG

                    skopeo copy \
                        --src-daemon-host "$DOCKER_HOST" \
                        --dest-tls-verify=false \
                        docker-daemon:nexops-ci-worker:$IMAGE_TAG \
                        docker://$REGISTRY/nexops-worker:$IMAGE_TAG
                '''
            }
        }

        stage('Deploy and Smoke Test') {
            steps {
                sh '''
                    set -eu
                    kubectl auth whoami
                    python3 scripts/ci-deploy.py
                '''
            }
        }
    }

    post {
        success {
            echo 'NexOps pipeline completed successfully!'
        }

        failure {
            echo 'NexOps pipeline failed. Review console output.'
        }
    }
}
