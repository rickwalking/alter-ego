Feature: Schedule an Instagram publish from the publish page
  As the owner on the dashboard publish page
  I want to pick a day and time for the Instagram post
  So that the carousel goes out then, as the Telegram "Agendar" does

  Scenario: Schedule a recommended slot
    Given a carousel the owner may publish on Instagram
    When the owner clicks "Agendar", picks a starred day and a recommended time
    Then the page sends that time and shows "Agendado para" with the day and time

  Scenario: Schedule another time
    Given the schedule picker is open
    When the owner types a date and a time (Brasília) and confirms
    Then the page sends that moment with its Brasília offset

  Scenario: A scheduled carousel shows its time
    Given the carousel is scheduled, from the site or from Telegram
    When the publish page loads
    Then it shows the scheduled time with "Mudar horário" and "Cancelar agendamento"

  Scenario: Cancel a schedule
    Given a scheduled carousel
    When the owner clicks "Cancelar agendamento"
    Then the schedule is cancelled and "Agendar" is offered again

  Scenario: A refused schedule says why
    Given the server refuses the time as past or too far ahead
    When the owner confirms
    Then the page shows the matching message and stays unscheduled

  Scenario: No schedule without the publish button
    Given a carousel the owner may not publish on Instagram yet
    When the publish page loads
    Then no schedule action is shown
