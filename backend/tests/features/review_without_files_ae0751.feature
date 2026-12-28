Feature: A carousel at its last step says whether it has its files

  Scenario: The files were not made
    Given a carousel at the final review whose files could not be made
    When a person opens it
    Then it says that the files are missing
    And an approval is refused
    When a person asks for the files
    Then they are made and the carousel can be approved

  Scenario: Making the files fails again
    Given a carousel at the final review without files
    When making them fails
    Then the answer says so and the files are still missing

  Scenario: The files are being made
    Given a carousel whose files are being made
    Then it says so
    And an approval waits, and nobody can start them a second time

  Scenario: Whoever made the files is gone
    Given files that are being made for longer than ten minutes
    Then the carousel says that they are missing

  Scenario: The files of a changed carousel fail
    Given a finished carousel that went back for new pictures
    When its new files cannot be made
    Then the earlier files are kept and the carousel says that new ones are owed
    And an approval waits for them

  Scenario: The last step itself failed
    Given a carousel whose last step failed while its files were made
    When a person asks for the files and they are made
    Then the carousel waits for its decision again, or is approved as before

  Scenario: A slide is the reason
    Given a carousel at its last step whose files could not be made
    When a person repairs the slide in the editor and saves
    Then the files are made

  Scenario: Before the last step
    Given a carousel that waits at another step, or that failed
    Then it says nothing about files, and they cannot be asked for
