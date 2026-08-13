# NovaMail — AI Email Campaign Automation Agent

A Streamlit app for managing contacts, writing AI-generated campaign emails, and sending them over SMTP, backed by a SQLite database.

# Project structure

app.py                        Streamlit entry point (home page)
requirements.txt
.env.example                  AI provider settings (copy to .env)
config/.env.example           SMTP settings (copy to config/.env)

pages/
  Dashboard.py                 Overview, KPIs, recent campaigns
  Analytics.py                 Open/click rate charts, campaign status breakdown
  Contacts.py                  Add / list / delete contacts
  Create_campaign.py           Write a campaign (AI or template), schedule it, send a test email
  Campaign_History.py          Past campaigns, process due emails, delete campaigns

utils/
  common.py                    Contact/campaign DB helpers, AI generation bridge, SMTP send bridge
  theme.py                     Dark/light theme, top bar, hamburger nav drawer

backend/
  config.py                    Reads AI_PROVIDER / API keys / generation settings from .env
  database.py                  SQLite persistence for contacts and campaigns
  ai/
    ai_adapter.py               Calls Groq (primary) or Gemini (fallback) to generate emails
    prompt_builder.py           Builds the prompt sent to the AI
    system_prompts.py           Prompt text/rules
    json_extractor.py           Parses and validates the AI's JSON response

src/services/
  email_service.py             SMTP client used for all real email sending

tests/
  test_connection.py           Standalone script to test the SMTP connection

## Setup

python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

## AI provider (.env)
cp .env.example .env

# Email sending (config/.env)
'''
config/.env (SMTP / Mailtrap, controls actual email sending)

Step by step:

Go to mailtrap.io → sign up for a free account → verify your email.
In the dashboard, go to Email Testing → Inboxes, open the default inbox (or create one).
Click the SMTP Settings tab, and in the "Integrations" dropdown pick any option (e.g. "Nodemailer" or just leave default) — it'll show you a Username and Password.
'''

## Command
cp config/.env.example config/.env

## Run

python tests/test_connection.py

''' should print SUCCESS, and the test email will appear in your Mailtrap inbox (not a real inbox). '''

streamlit run app.py

''' Open the URL Streamlit prints '''


# Screenshots

![Home](images/home.png)

![Menu](images/drop_down_menu.png)

![Email Generation](images/email_generation.png)

![Sending Email](images/sending_email.png)

![Sample Mail](images/sample_mail.png)

![Creating Campaign](images/creating_campaign.png)

![Campaign Records](images/campaign_records.png)

![Campaign Analytics](images/campaign_analytics.png)

![Campaign Dashboard](images/campaign_dashboard.png)

![Actions](images/actions.png)

![Activity](images/activity.png)

![Contact Management](images/contact_management.png)

![Deleting Contacts](images/deleting_contact.png)