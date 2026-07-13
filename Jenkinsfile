pipeline {
    agent none

    stages {
        stage('Risk Engine tests') {
            agent {
                docker { image 'python:3.12-slim' }
            }
            steps {
                dir('risk-engine') {
                    sh 'pip install --quiet -r requirements-dev.txt'
                    sh 'python -m pytest -q'
                }
            }
        }

        stage('Helm lint') {
            agent {
                docker { image 'alpine/helm:3.15.3'; args '--entrypoint=""' }
            }
            steps {
                sh 'helm lint deploy/helm/trust-mesh'
                sh 'helm template qa deploy/helm/trust-mesh > /dev/null'
            }
        }

        stage('Kamailio config validation') {
            agent {
                docker { image 'debian:bookworm-slim' }
            }
            steps {
                sh '''
                    apt-get update -qq
                    apt-get install -y -qq --no-install-recommends kamailio kamailio-extra-modules kamailio-utils-modules kamailio-json-modules >/dev/null
                    for leg in ingress leg-a leg-b; do
                        echo "=== $leg ==="
                        cp sbc/kamailio/$leg/kamailio.cfg /etc/kamailio/kamailio.cfg
                        cp sbc/kamailio/$leg/dispatcher.list /etc/kamailio/dispatcher.list
                        kamailio -c -f /etc/kamailio/kamailio.cfg
                    done
                '''
            }
        }
    }
}
