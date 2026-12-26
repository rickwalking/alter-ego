Feature: One carousel's files do not hold up the others
  As the person who runs the studio
  I want new files for every changed carousel
  So that one text that does not fit stops only its own files

  Scenario: Files that cannot be made do not stop the next carousel
    Given two changed carousels, and the files of the first cannot be made
    When the worker makes the waiting files
    Then the second gets its files and the first still waits

  Scenario: A failed carousel is tried again
    Given a carousel whose files could not be made
    When it changes or half an hour passes
    Then the worker tries it again, and not before
