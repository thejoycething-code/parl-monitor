# config/secrets.yaml as references into Proton Pass: no secret values here.
# Generate the real (gitignored) file with:  tools/secrets_from_pass.sh
# Secrets live in the CitizenGO vault; the IDs below are not secret.

anthropic_api_key: "{{ pass://CitizenGO/Claude API key/secret }}"
asana_pat: "{{ pass://CitizenGO/Asana token – Parliamentary Monitor/secret }}"
asana_workspace: '826488630492934'
slack_channel_id: C9RH217PZ
slack_team_id: T066M0LAJ
slack_bot_token: "{{ pass://CitizenGO/Slack OAuth token/secret }}"
slack_dm_user_id: U05LJP0BT61
congress_api_key: "{{ pass://CitizenGO/Congress.gov API key (api.data.gov)/secret }}"
openstates_api_key: "{{ pass://CitizenGO/OpenStates API key/secret }}"
meta_ad_library_token: "{{ pass://CitizenGO/Meta Ad Library token/secret }}"
