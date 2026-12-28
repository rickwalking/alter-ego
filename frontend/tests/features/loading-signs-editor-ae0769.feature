Feature: The slide editor and the review page show what they are waiting for
  As a person who edits and reviews a carousel
  I want to see that something is loading, being saved or being made
  So that I know whether to wait and never wonder whether a button worked

  Scenario: Saving is seen in the bar
    Given the slides open in the editor
    When a text is changed
    Then the bar shows a moving sign with "Saving…" until everything is saved

  Scenario: A very short save does not flicker
    Given a save that takes only a moment
    When it ends
    Then "Saving…" stays for a short minimum time and the save itself is not delayed

  Scenario: A change that is not saved
    When a save fails
    Then the bar says at once that it is not saved, with its own sign and colour

  Scenario: The bar stays where it is
    When the words of the saving sign change
    Then the place for them is as wide as the longest of them

  Scenario: The slides are written again
    Given a run that rewrites the slides
    When the editor is open
    Then every slide carries a sign and its earlier look stays under it

  Scenario: Only the changed slides are made again
    Given a finished carousel with one changed slide
    When its changes are saved and the files are made
    Then only that slide carries the sign

  Scenario: Files made again without named slides
    Given a finished carousel whose files are being made
    When the server does not say for which slides
    Then all slides carry the sign

  Scenario: Files that could not be made
    Given slides with the sign of files being made
    When making them fails
    Then the sign goes away

  Scenario: A picture is drawn again over the earlier one
    Given pictures that are being made again
    When the server says which slide is drawn
    Then that slide alone says so and keeps its earlier picture

  Scenario: A picture the person asked for is being drawn
    Given a picture asked for on one slide
    When it is being drawn
    Then that slide carries a sign until the picture is there or failed

  Scenario: The editor opens
    When the slides are still being read
    Then the page shows the shape of the bar, the slides, the stage and the panel

  Scenario: A picture on a slide is still downloading
    Given a slide drawn with a picture that is not there yet
    When the slide shows
    Then the place of the picture is marked until it arrives

  Scenario: A picture on a slide cannot be loaded
    When the picture of a slide fails to load
    Then the slide says so in words

  Scenario: Reading the versions
    When the list of versions opens
    Then lines hold its place until it is read

  Scenario: A button that started its work
    When a version or the newer slides are asked for
    Then the button shows it at once and cannot be pressed again

  Scenario: The review page opens
    When it is not known yet how the carousel is
    Then the page shows the shape of the slides, the decision and the texts

  Scenario: A finished slide is still downloading
    When a slide of the review page is not there yet
    Then its place is marked until it is, and says so in words when it fails

  Scenario: The files are made while the review page is open
    Given a carousel whose files are being made
    When the review page is open
    Then every slide carries a sign and keeps its earlier picture
    And the sign goes away when the files are there or could not be made

  Scenario: Another cover is chosen
    When the first slide is made again with another cover
    Then only the first slide carries the sign

  Scenario: One decision is on its way
    When a change is asked for
    Then the button that was pressed shows it, and no decision can be pressed twice

  Scenario: The blog text is being read
    When the blog tab opens
    Then lines hold the place of the text until it is there

  Scenario: Less motion
    Given a person who asked for less motion
    When something loads or is being made
    Then the signs stand still
