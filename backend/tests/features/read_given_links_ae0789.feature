Feature: A link the person adds is read, or they are told
  The app reads each link given as material. A link it cannot read is never summed up.

  Scenario: A busy page is asked again
    Given a page that answers "too many requests" once
    When the app reads it
    Then it waits and gets the page

  Scenario: Wikipedia is told who is asking
    Given a page of Wikipedia or a sister site
    When the app reads it
    Then the request has the app's name and a web address as contact

  Scenario: Other sites get the usual headers
    Given a page of another site
    When the app reads it
    Then the request does not have the app's name

  Scenario: A page that stays busy is given up
    Given a page that always answers "too many requests"
    When the app reads it
    Then it stops after the last try

  Scenario: A page that asks for a long wait is not waited for
    Given a page that asks to come back in an hour
    When the app reads it
    Then it stops at once

  Scenario: A link is requested once
    Given a link given as material
    When the research starts
    Then its text and its facts come from one request

  Scenario: A link that cannot be read is never summed up
    Given a link whose page cannot be read
    When the research is summed up
    Then no model is asked about it
    And its finding says it was not read

  Scenario: A link that was not read is no source
    Given a link that was not read and a page that was
    When the outline and the slides are written
    Then only the page that was read is given to them

  Scenario: The person's material weighs more
    Given a link the person gave and a page found by search
    When the outline is written
    Then the link's text is marked as the main material
    And the other page as an addition to it

  Scenario: Pasted text takes the place of the link
    Given a research with an unread link and a page
    When the person pastes the text of the link
    Then only that text is summed up
    And the finding of the page stays

  Scenario: Text pasted for a source that was read changes nothing
    Given a research whose sources were all read
    When a text is sent for one of them
    Then the research stays as it was

  Scenario: The autopilot waits for the person when a link was not read
    Given a carousel on autopilot with a link that was not read
    When the research is done
    Then the autopilot stops and says why

  Scenario: A link the scout found does not stop the owner's autopilot
    Given a carousel the scout started from a link nobody could read
    When its research has enough other sources
    Then it goes on

  Scenario: Text is pasted only at the research review
    Given a carousel at the outline review
    When a text is sent for a link
    Then it is refused

  Scenario: Findings are in Portuguese
    Given a source in any language
    When it is summed up
    Then the model is asked to write in Brazilian Portuguese from the text only

  Scenario: A wiki page has no author and no day
    Given a wiki page whose data has its day of creation
    When its facts are read
    Then author and day are unknown
