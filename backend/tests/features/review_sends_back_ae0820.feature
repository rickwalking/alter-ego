Feature: A carousel sent back by its final review can be finished again
  As the person who reviews a carousel
  I want the slides step to work again after I asked for other texts
  So that the carousel comes back to its review with new files

  Scenario: The new texts are approved and the carousel is reviewed again
    Given a carousel whose files exist and that waits for its final approval
    When other texts are asked for and written
    Then the editor offers the new texts, none of them approved
    And finishing needs every slide approved
    And finishing makes the files from the new texts and opens the review again

  Scenario: A change made after the send-back is in the new files
    Given a carousel that its review sent back
    When a person changes a slide, approves all of them and finishes
    Then the new files are made from the changed slide

  Scenario: New texts wait in the editor before their pictures
    Given a carousel whose texts were written again
    When its pictures were not started yet
    Then the editor shows it at its texts and not as finished

  Scenario: New pictures are approved again
    Given a carousel whose slides were approved without a change
    When its review sends it back for other pictures only
    Then no slide counts as approved any more
    And it comes back to its review once they are approved

  Scenario: A carousel that was already stuck goes on
    Given a sent-back carousel whose changes were saved as if it were finished
    When its slides are approved and finished
    Then it waits in its final review with that change

  Scenario: A finished carousel is edited as before
    Given a carousel with files that stands at its last step
    When it is opened in the editor
    Then its own slides are shown as finished
    And an old state of its workflow changes nothing about that

  Scenario: A page does not save into a review that has begun
    Given a sent-back carousel whose slide is being saved
    When it reaches its final review meanwhile
    Then the save is refused and nothing is stored

  Scenario: Changes that wait hold an approval from outside the editor
    Given a carousel that its review sent back
    When a changed slide waits in the editor
    Then an approval of the pictures from outside the editor is held
    And changes to the texts from before the send-back hold nothing
