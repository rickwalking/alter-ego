Feature: A link that could not be read is shown to the person

  Scenario: The person is told which link was not read
    Given a finding of a link that was not read
    When the research review is shown
    Then it names the link and says the text can be pasted

  Scenario: The pasted text is sent
    Given a link that was not read
    When the person pastes its text and sends it
    Then the text is sent with the place of the link

  Scenario: Nothing is sent without a text
    Given a link that was not read
    When the box is empty
    Then the button does nothing

  Scenario: A past step only tells
    Given a research that is no longer under review
    When it is shown
    Then there is no box
