Feature: Image prompt review
  As a content reviewer
  I want to inspect the image prompts created for each carousel slide
  So that I can see the visual direction behind each picture

  Scenario: Review prompts on the slides step before approving
    Given an editorial workflow is awaiting review on the slides step
    And the workflow state contains image prompts for each slide
    When I open the slides step
    Then I should see the slide image prompts
    And each prompt should include the slide title and generated prompt text
    And the prompt text should be read-only

  Scenario: Hide prompt review when no image prompts are available
    Given an editorial workflow is awaiting review on the slides step
    And the workflow state does not contain slide image prompts
    When I open the slides step
    Then I should not see the slide image prompt review

  Scenario: Keep prompt review scoped to the slides step
    Given an editorial workflow state contains slide image prompts
    When I open another step
    Then I should not see the slide image prompt review
