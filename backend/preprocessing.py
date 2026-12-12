
def preprocess_review(review: str) -> str:
    """
    Prepare a user review for sentiment prediction.

    Keep the text format consistent with the training data.
    """

    if not isinstance(review, str):
        raise ValueError("Review must be a string.")

    review = review.strip()

    if not review:
        raise ValueError("Review cannot be empty.")

    return review
