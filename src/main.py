from core.pipline import IntelligenceOrchestrator
from utils.logger import get_logger
from utils.fields_select import select_fields_from_user
from time import sleep

logger = get_logger(__name__)


def main():

    # -----------------------------
    # 1️⃣ إدخال اسم الشركة
    # -----------------------------
    company_name = input("Enter company name: ")

    orchestrator = IntelligenceOrchestrator()

    # -----------------------------
    # 2️⃣ اختيار الحقول
    # -----------------------------
    fields_to_extract = select_fields_from_user()

    # -----------------------------
    # 3️⃣ تشغيل pipeline
    # -----------------------------
    max_attempts = 3

    for attempt in range(1, max_attempts + 1):

        try:
            logger.info(
                f"🚀 Starting pipeline for '{company_name}' (Attempt {attempt})"
            )

            report = orchestrator.run_company_mode(
                company_name=company_name,
                fields_to_extract=fields_to_extract,
                top_n=5
            )

            logger.info("✅ Pipeline completed successfully!")
            break

        except Exception as e:

            logger.error(f"❌ Pipeline failed: {e}")

            if attempt < max_attempts:
                wait_time = attempt * 5
                logger.info(f"⏳ Retrying in {wait_time}s...")
                sleep(wait_time)
            else:
                logger.critical("💥 Maximum retries reached. Exiting.")
                return


if __name__ == "__main__":
    main()