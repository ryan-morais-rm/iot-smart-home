# Makefile para automação do Sistema de Segurança Residencial

.PHONY: up down restart logs status healthcheck simulate db-shell asterisk-cli mqtt-sub

up:
	docker compose up -d

down:
	docker compose down

restart:
	docker compose restart

logs:
	docker compose logs -f

status:
	docker compose ps

healthcheck:
	bash ./scripts/healthcheck.sh

simulate:
	python3 ./scripts/simular_invasao.py

db-shell:
	docker exec -it mysql_seguranca mysql -u seg_user -pSenhaUserDb123! seguranca_residencial

asterisk-cli:
	docker exec -it asterisk asterisk -rvvv

mqtt-sub:
	docker exec -it mosquitto mosquitto_sub -u homeassistant -P SenhaHaMqtt123! -t "residencia/#" -v
