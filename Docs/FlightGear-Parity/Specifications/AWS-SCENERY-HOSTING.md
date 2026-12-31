# AWS scenery hosting setup

Current delivery status: the approved deployment created a private S3 bucket, but AWS rejected CloudFront pending account verification. The private scenery upload is complete and verified: 5,177 chunks totaling18,401,334,782bytes. Counts/sizes and authenticated manifest/sample hashes match; anonymous access returns403. The full offline game and disabled cloud settings remain unchanged. See the deployment-attempt section for exact evidence and recovery steps.

## Proposed configuration for review

Private S3 Standard bucket in US East (N. Virginia), `us-east-1`, with all S3 public-access blocks enabled, ACLs disabled and AES256 server-side encryption. A CloudFront distribution signs origin requests using Origin Access Control and serves only HTTPS GET/HEAD. Its default AWS domain/certificate avoids domain registration or a separate certificate purchase. The CloudFront URL is publicly readable by anyone who knows an object URL; the S3 bucket itself is private. This version does not implement viewer passwords or signed viewer URLs. Review that publication choice before deployment.

The template uses standard pay-as-you-go services, not a paid flat-rate subscription. It creates no EC2 server, database, NAT gateway, IAM user/access key, domain registration or account-wide budget. S3 storage is roughly $0.40-$0.50/month for this bundle at an illustrative $0.023/GB-month; request and CDN delivery fees are additional and depend on region, usage and account credits. This is an estimate, not a quote or hard cap. CloudFront also offers flat-rate plans beginning at $0/month; eligibility and included services differ, so do not assume this template enrolls in that offer. Review account pricing before creating resources. A $5 monthly AWS budget notification is useful, but alerts do not stop spending.

Template: `Tools/CloudScenery/aws-scenery-stack.json`. It creates one bucket, one bucket policy, one CloudFront OAC, one cache policy and one distribution. No dynamic content transformation or compression is enabled. The source object layout and byte hashes stay intact.

## First step: sign in

Open https://console.aws.amazon.com/ and sign in to an existing AWS account, or create an account at https://aws.amazon.com/free/. Enter billing details, passwords and MFA directly in AWS, never in chat. Use a non-root identity for routine deployment; if an account must first be created, complete account-owner setup and MFA in AWS.

The official Amazon-signed AWS CLI was extracted into `Tools/AWSCLI/Amazon/AWSCLIV2`. No global PATH change was made. `Tools/CloudScenery/Login-AWS.cmd` starts its browser-based `aws login --profile flightline --region us-east-1` flow using short-lived credentials. If your organization requires IAM Identity Center, use its SSO flow/profile instead and pass `--profile` to the helper. Credentials belong in the AWS CLI's normal per-user storage, not in the game, hosting bundle or chat.

## Repeatable setup

Use the project's existing Python runtime and `Tools/CloudScenery/aws_host.py`:

1. `plan` creates a local review file at `Saved/AWSSetup/scenery-plan.json`. It makes no AWS calls.
2. After CLI sign-in, `validate` checks the account and asks AWS to validate the template. It creates no infrastructure. This AWS validation has not yet run because no account is connected.
3. After configuration, cost and public-CDN review, `create --apply` deploys the template. CloudFront provisioning can take several minutes. This step can incur charges.
4. `upload --apply` copies immutable ZIP chunks, notices and the pinned manifest under `scenery/<manifest-sha256>/`. Run this one-time bulk upload while the simulator is closed. It preserves other bucket content and does not use a destructive sync/delete option. It publishes approximately 18.5GB of prepared content via the CDN.
5. `verify` checks the remote manifest hash, downloads and validates one real chunk with the actual cache service, and confirms direct anonymous S3 access returns 403. It requires a matching completed-upload receipt. Additional whole-region and worn-VR testing remains separate.
6. `enable --apply` requires matching endpoint proof, backs up the compact client's cloud settings, then sets only its HTTPS origin and enabled flag. The 5GB budget, offline launcher and calibration remain unchanged.

Defaults: profile `flightline`, stack `flightline-scenery`, region `us-east-1`. Do not reuse an existing unrelated stack name. The helper does not automatically create resources on sign-in, upload during a test, or enable the game simply because a template was validated.

## Retention and rollback

Cloud downloads remain disabled until the final enable step. To return to cached offline play, use `Launch-Offline.cmd` or set enabled=false. The full offline installation remains independent.

The bucket has Retain policies: deleting the CloudFormation stack leaves the scenery bucket and its storage charges in place. CloudFront and other non-retained resources are removed by normal stack deletion. Cleanup of retained data must be an explicit later decision; this tool contains no remote deletion operation. Do not delete local scenery/source data merely because an upload command returns successfully.

## Sources and validation limits

- [AWS S3 pricing](https://aws.amazon.com/s3/pricing/)
- [AWS CloudFront pricing and plan differences](https://aws.amazon.com/cloudfront/pricing/)
- [CloudFront private S3 origins and OAC](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
- [AWS browser-based CLI sign-in](https://docs.aws.amazon.com/signin/latest/userguide/command-line-sign-in.html)
- [AWS official CLI installers](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)

Local configuration/plan checks do not establish AWS account permissions, successful provisioning, real WAN performance, billing eligibility, or VR comfort. Those are recorded only after execution. AWS Core was found in the plugin directory but is not installed; the setup uses the official local CLI instead and requires no extra plugin installation.


## Installer downloads alongside scenery

The user also requests a downloadable Windows installer. See [installer specification](AWS-INSTALLER-DISTRIBUTION.md). The same private bucket and CDN serve both deliverables; no EC2 instance is required. After scenery endpoint verification, build with `Tools/CloudScenery/build_installer.py --test --use-verified-host`, then use `aws_host.py upload-installer --apply` and `verify-installer`. Publishing rejects an installer without the correct verified scenery origin. The download page is `https://<distribution>/downloads/index.html`; installer objects use `downloads/<installer-sha256>/`. Uploading never embeds AWS credentials. Full HTTPS download/hash verification is separate from Windows publisher signing, which is currently unconfigured.


## Deployment attempt: CloudFront account verification blocked

The user approved the reviewed usage charges and public download URLs. AWS authentication and server-side template validation succeeded. Stack `flightline-scenery` then reached ROLLBACK_COMPLETE because CloudFront returned HTTP 403 requiring AWS account verification through Support. This is an AWS service restriction, not a local sandbox/approval rejection. No distribution or public download endpoint was created. Do not weaken the S3 public-access blocks to work around it.

The stack retained its private S3 bucket, `flightline-scenery-scenerybucket-zxckh4rymz0r`, under the template's retention policy. `aws_host.py upload-storage --apply` can complete the approved private scenery storage independently, with expected-owner/project-tag/public-access checks, complete remote chunk count/size validation, authenticated manifest/sample hashes and anonymous403 verification. Its receipt is `Saved/AWSSetup/storage-upload-receipt.json` once completed; do not infer completion while that receipt is absent.

The CloudFront error and stack records are preserved in `Saved/AWSSetup/failed-stack-events.json` and `failed-stack-resources.json`. Prepared case text is `Saved/AWSSetup/AWS-SUPPORT-REQUEST.txt`. No support correspondence has been submitted automatically. AWS must clear the account restriction before public delivery can be created; do not retry alternate accounts/identities as a bypass.

After AWS confirms verification, validate and deploy a recovery stack with the same retained bucket, for example `aws_host.py create --stack flightline-delivery --existing-bucket flightline-scenery-scenerybucket-zxckh4rymz0r --apply`. The revised template's ExistingBucketName parameter reuses storage, avoiding a duplicate data upload/bucket. Use that recovery stack name for following upload/verify/enable/installer commands. The old rolled-back stack cannot be updated in place. No automatic deletion of its history or retained scenery is performed.

The live installer now includes a dataset-pinned host-default file. Explicit Cloud launch can use that default when an older preparation install retains blank settings; Offline never activates it, and existing disabled/custom origins remain unchanged. The final live-origin installer must pass real cloud-upgrade startup/download testing before upload. Four new resolver regressions pass (35 cache tests total). Public endpoint and installer delivery remain unqualified while CloudFront is blocked.


## Single-player cost estimate

For the current approximately 20 GB of hosted scenery plus one installer, budget about USD 0.50-1.00/month before tax and promotional credits. S3 Standard storage in us-east-1 is approximately USD 0.42/month, plus small request charges. This configuration uses no EC2 server, custom domain, paid logging/WAF service or GPU cloud compute.

CloudFront pay-as-you-go currently includes 1 TB outbound transfer and 10 million HTTP/HTTPS requests per month shared across the account. At the client's configured 2 MB/s cap, continuous downloading for 30 minutes on each of 30 days is approximately 108 GB/month; repeated cached routes should use less. One installer download is about 1.04 GB. The estimate assumes no unrelated account usage exhausts the allowance and no other people consume the public URLs. It is not a spending cap. Billing alerts do not stop spending.


## Verified private storage and support-case handoff

Private S3 upload completed at2026-12-31T13:00:14Z. See `Saved/AWSSetup/storage-upload-receipt.json`. All5,177chunk objects have exactly the expected keys and sizes. The downloaded manifest and sample chunk match their pinned SHA-256 values. All four S3 public-access blocks remain enabled; anonymous access is denied. CloudFront and installer public delivery are still unavailable.

The user requested help submitting the AWS account-verification request. The Support API returned SubscriptionRequiredException; no paid support upgrade was made. A native browser read was rejected by automatic approval review because the selected Edge window was titled as an unrelated personal page. A separate Edge browser connector was unavailable. Case text is prepared, but no Support case has been submitted. The safe next step is a dedicated AWS Support window identified by its AWS title before any page inspection. The existing personal browsing window will not be read as a workaround.
