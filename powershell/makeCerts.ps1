# aws setting
$newThingName = "fuga0101"
$policyName = "all"

# local setting
$uuid = [Guid]::NewGuid().ToString()
$routeCA1Url = "https://www.amazontrust.com/repository/AmazonRootCA1.pem"
$newDir =  $newThingName + "_" + $uuid
$certFileName = 'certificate'
$prvFileName = 'private'
$routeCAFileName = 'routeCA'

mkdir $newDir
cd $newDir

#aws iot core
wget $routeCA1Url -OutFile $routeCAFileName
aws iot create-thing --thing-name $newThingName
$ans_ = aws iot create-keys-and-certificate --set-as-active --public-key-outfile public.key --private-key-outfile $prvFileName --certificate-pem-outfile  $certFileName | ConvertFrom-Json
$certificateArn = $ans_.certificateArn
aws iot attach-policy --target $certificateArn --policy-name $policyName
aws iot attach-thing-principal --principal $certificateArn --thing-name $newThingName

#openssl
mkdir "certs"
openssl rsa -in $prvFileName -inform PEM -out certs/private.der -outform DER
openssl x509 -in $certFileName -inform PEM -out certs/certificate.der -outform DER
openssl x509 -in $routeCAFileName -out certs/routeca.der -inform PEM -outform DER