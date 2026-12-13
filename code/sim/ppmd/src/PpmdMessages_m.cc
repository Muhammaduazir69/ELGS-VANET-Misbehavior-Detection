//
// Generated file, do not edit! Created by opp_msgtool 6.0 from PpmdMessages.msg.
//

// Disable warnings about unused variables, empty switch stmts, etc:
#ifdef _MSC_VER
#  pragma warning(disable:4101)
#  pragma warning(disable:4065)
#endif

#if defined(__clang__)
#  pragma clang diagnostic ignored "-Wshadow"
#  pragma clang diagnostic ignored "-Wconversion"
#  pragma clang diagnostic ignored "-Wunused-parameter"
#  pragma clang diagnostic ignored "-Wc++98-compat"
#  pragma clang diagnostic ignored "-Wunreachable-code-break"
#  pragma clang diagnostic ignored "-Wold-style-cast"
#elif defined(__GNUC__)
#  pragma GCC diagnostic ignored "-Wshadow"
#  pragma GCC diagnostic ignored "-Wconversion"
#  pragma GCC diagnostic ignored "-Wunused-parameter"
#  pragma GCC diagnostic ignored "-Wold-style-cast"
#  pragma GCC diagnostic ignored "-Wsuggest-attribute=noreturn"
#  pragma GCC diagnostic ignored "-Wfloat-conversion"
#endif

#include <iostream>
#include <sstream>
#include <memory>
#include <type_traits>
#include "PpmdMessages_m.h"

namespace omnetpp {

// Template pack/unpack rules. They are declared *after* a1l type-specific pack functions for multiple reasons.
// They are in the omnetpp namespace, to allow them to be found by argument-dependent lookup via the cCommBuffer argument

// Packing/unpacking an std::vector
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::vector<T,A>& v)
{
    int n = v.size();
    doParsimPacking(buffer, n);
    for (int i = 0; i < n; i++)
        doParsimPacking(buffer, v[i]);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::vector<T,A>& v)
{
    int n;
    doParsimUnpacking(buffer, n);
    v.resize(n);
    for (int i = 0; i < n; i++)
        doParsimUnpacking(buffer, v[i]);
}

// Packing/unpacking an std::list
template<typename T, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::list<T,A>& l)
{
    doParsimPacking(buffer, (int)l.size());
    for (typename std::list<T,A>::const_iterator it = l.begin(); it != l.end(); ++it)
        doParsimPacking(buffer, (T&)*it);
}

template<typename T, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::list<T,A>& l)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        l.push_back(T());
        doParsimUnpacking(buffer, l.back());
    }
}

// Packing/unpacking an std::set
template<typename T, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::set<T,Tr,A>& s)
{
    doParsimPacking(buffer, (int)s.size());
    for (typename std::set<T,Tr,A>::const_iterator it = s.begin(); it != s.end(); ++it)
        doParsimPacking(buffer, *it);
}

template<typename T, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::set<T,Tr,A>& s)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        T x;
        doParsimUnpacking(buffer, x);
        s.insert(x);
    }
}

// Packing/unpacking an std::map
template<typename K, typename V, typename Tr, typename A>
void doParsimPacking(omnetpp::cCommBuffer *buffer, const std::map<K,V,Tr,A>& m)
{
    doParsimPacking(buffer, (int)m.size());
    for (typename std::map<K,V,Tr,A>::const_iterator it = m.begin(); it != m.end(); ++it) {
        doParsimPacking(buffer, it->first);
        doParsimPacking(buffer, it->second);
    }
}

template<typename K, typename V, typename Tr, typename A>
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, std::map<K,V,Tr,A>& m)
{
    int n;
    doParsimUnpacking(buffer, n);
    for (int i = 0; i < n; i++) {
        K k; V v;
        doParsimUnpacking(buffer, k);
        doParsimUnpacking(buffer, v);
        m[k] = v;
    }
}

// Default pack/unpack function for arrays
template<typename T>
void doParsimArrayPacking(omnetpp::cCommBuffer *b, const T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimPacking(b, t[i]);
}

template<typename T>
void doParsimArrayUnpacking(omnetpp::cCommBuffer *b, T *t, int n)
{
    for (int i = 0; i < n; i++)
        doParsimUnpacking(b, t[i]);
}

// Default rule to prevent compiler from choosing base class' doParsimPacking() function
template<typename T>
void doParsimPacking(omnetpp::cCommBuffer *, const T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimPacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

template<typename T>
void doParsimUnpacking(omnetpp::cCommBuffer *, T& t)
{
    throw omnetpp::cRuntimeError("Parsim error: No doParsimUnpacking() function for type %s", omnetpp::opp_typename(typeid(t)));
}

}  // namespace omnetpp

namespace ppmd {

Register_Class(Beacon)

Beacon::Beacon(const char *name, short kind) : ::veins::BaseFrame1609_4(name, kind)
{
}

Beacon::Beacon(const Beacon& other) : ::veins::BaseFrame1609_4(other)
{
    copy(other);
}

Beacon::~Beacon()
{
}

Beacon& Beacon::operator=(const Beacon& other)
{
    if (this == &other) return *this;
    ::veins::BaseFrame1609_4::operator=(other);
    copy(other);
    return *this;
}

void Beacon::copy(const Beacon& other)
{
    this->claimedPos = other.claimedPos;
    this->claimedSpeed = other.claimedSpeed;
    this->genTime = other.genTime;
    this->linkId = other.linkId;
    this->epoch = other.epoch;
    this->digest = other.digest;
    this->certAttached = other.certAttached;
    this->gtVehicle = other.gtVehicle;
    this->gtAttack = other.gtAttack;
    this->gtFalse = other.gtFalse;
    this->gtGhost = other.gtGhost;
}

void Beacon::parsimPack(omnetpp::cCommBuffer *b) const
{
    ::veins::BaseFrame1609_4::parsimPack(b);
    doParsimPacking(b,this->claimedPos);
    doParsimPacking(b,this->claimedSpeed);
    doParsimPacking(b,this->genTime);
    doParsimPacking(b,this->linkId);
    doParsimPacking(b,this->epoch);
    doParsimPacking(b,this->digest);
    doParsimPacking(b,this->certAttached);
    doParsimPacking(b,this->gtVehicle);
    doParsimPacking(b,this->gtAttack);
    doParsimPacking(b,this->gtFalse);
    doParsimPacking(b,this->gtGhost);
}

void Beacon::parsimUnpack(omnetpp::cCommBuffer *b)
{
    ::veins::BaseFrame1609_4::parsimUnpack(b);
    doParsimUnpacking(b,this->claimedPos);
    doParsimUnpacking(b,this->claimedSpeed);
    doParsimUnpacking(b,this->genTime);
    doParsimUnpacking(b,this->linkId);
    doParsimUnpacking(b,this->epoch);
    doParsimUnpacking(b,this->digest);
    doParsimUnpacking(b,this->certAttached);
    doParsimUnpacking(b,this->gtVehicle);
    doParsimUnpacking(b,this->gtAttack);
    doParsimUnpacking(b,this->gtFalse);
    doParsimUnpacking(b,this->gtGhost);
}

const ::veins::Coord& Beacon::getClaimedPos() const
{
    return this->claimedPos;
}

void Beacon::setClaimedPos(const ::veins::Coord& claimedPos)
{
    this->claimedPos = claimedPos;
}

const ::veins::Coord& Beacon::getClaimedSpeed() const
{
    return this->claimedSpeed;
}

void Beacon::setClaimedSpeed(const ::veins::Coord& claimedSpeed)
{
    this->claimedSpeed = claimedSpeed;
}

::omnetpp::simtime_t Beacon::getGenTime() const
{
    return this->genTime;
}

void Beacon::setGenTime(::omnetpp::simtime_t genTime)
{
    this->genTime = genTime;
}

uint64_t Beacon::getLinkId() const
{
    return this->linkId;
}

void Beacon::setLinkId(uint64_t linkId)
{
    this->linkId = linkId;
}

int Beacon::getEpoch() const
{
    return this->epoch;
}

void Beacon::setEpoch(int epoch)
{
    this->epoch = epoch;
}

uint64_t Beacon::getDigest() const
{
    return this->digest;
}

void Beacon::setDigest(uint64_t digest)
{
    this->digest = digest;
}

bool Beacon::getCertAttached() const
{
    return this->certAttached;
}

void Beacon::setCertAttached(bool certAttached)
{
    this->certAttached = certAttached;
}

int Beacon::getGtVehicle() const
{
    return this->gtVehicle;
}

void Beacon::setGtVehicle(int gtVehicle)
{
    this->gtVehicle = gtVehicle;
}

int Beacon::getGtAttack() const
{
    return this->gtAttack;
}

void Beacon::setGtAttack(int gtAttack)
{
    this->gtAttack = gtAttack;
}

bool Beacon::getGtFalse() const
{
    return this->gtFalse;
}

void Beacon::setGtFalse(bool gtFalse)
{
    this->gtFalse = gtFalse;
}

bool Beacon::getGtGhost() const
{
    return this->gtGhost;
}

void Beacon::setGtGhost(bool gtGhost)
{
    this->gtGhost = gtGhost;
}

class BeaconDescriptor : public omnetpp::cClassDescriptor
{
  private:
    mutable const char **propertyNames;
    enum FieldConstants {
        FIELD_claimedPos,
        FIELD_claimedSpeed,
        FIELD_genTime,
        FIELD_linkId,
        FIELD_epoch,
        FIELD_digest,
        FIELD_certAttached,
        FIELD_gtVehicle,
        FIELD_gtAttack,
        FIELD_gtFalse,
        FIELD_gtGhost,
    };
  public:
    BeaconDescriptor();
    virtual ~BeaconDescriptor();

    virtual bool doesSupport(omnetpp::cObject *obj) const override;
    virtual const char **getPropertyNames() const override;
    virtual const char *getProperty(const char *propertyName) const override;
    virtual int getFieldCount() const override;
    virtual const char *getFieldName(int field) const override;
    virtual int findField(const char *fieldName) const override;
    virtual unsigned int getFieldTypeFlags(int field) const override;
    virtual const char *getFieldTypeString(int field) const override;
    virtual const char **getFieldPropertyNames(int field) const override;
    virtual const char *getFieldProperty(int field, const char *propertyName) const override;
    virtual int getFieldArraySize(omnetpp::any_ptr object, int field) const override;
    virtual void setFieldArraySize(omnetpp::any_ptr object, int field, int size) const override;

    virtual const char *getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const override;
    virtual std::string getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const override;
    virtual omnetpp::cValue getFieldValue(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const override;

    virtual const char *getFieldStructName(int field) const override;
    virtual omnetpp::any_ptr getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const override;
};

Register_ClassDescriptor(BeaconDescriptor)

BeaconDescriptor::BeaconDescriptor() : omnetpp::cClassDescriptor(omnetpp::opp_typename(typeid(ppmd::Beacon)), "veins::BaseFrame1609_4")
{
    propertyNames = nullptr;
}

BeaconDescriptor::~BeaconDescriptor()
{
    delete[] propertyNames;
}

bool BeaconDescriptor::doesSupport(omnetpp::cObject *obj) const
{
    return dynamic_cast<Beacon *>(obj)!=nullptr;
}

const char **BeaconDescriptor::getPropertyNames() const
{
    if (!propertyNames) {
        static const char *names[] = {  nullptr };
        omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
        const char **baseNames = base ? base->getPropertyNames() : nullptr;
        propertyNames = mergeLists(baseNames, names);
    }
    return propertyNames;
}

const char *BeaconDescriptor::getProperty(const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? base->getProperty(propertyName) : nullptr;
}

int BeaconDescriptor::getFieldCount() const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? 11+base->getFieldCount() : 11;
}

unsigned int BeaconDescriptor::getFieldTypeFlags(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeFlags(field);
        field -= base->getFieldCount();
    }
    static unsigned int fieldTypeFlags[] = {
        0,    // FIELD_claimedPos
        0,    // FIELD_claimedSpeed
        FD_ISEDITABLE,    // FIELD_genTime
        FD_ISEDITABLE,    // FIELD_linkId
        FD_ISEDITABLE,    // FIELD_epoch
        FD_ISEDITABLE,    // FIELD_digest
        FD_ISEDITABLE,    // FIELD_certAttached
        FD_ISEDITABLE,    // FIELD_gtVehicle
        FD_ISEDITABLE,    // FIELD_gtAttack
        FD_ISEDITABLE,    // FIELD_gtFalse
        FD_ISEDITABLE,    // FIELD_gtGhost
    };
    return (field >= 0 && field < 11) ? fieldTypeFlags[field] : 0;
}

const char *BeaconDescriptor::getFieldName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldName(field);
        field -= base->getFieldCount();
    }
    static const char *fieldNames[] = {
        "claimedPos",
        "claimedSpeed",
        "genTime",
        "linkId",
        "epoch",
        "digest",
        "certAttached",
        "gtVehicle",
        "gtAttack",
        "gtFalse",
        "gtGhost",
    };
    return (field >= 0 && field < 11) ? fieldNames[field] : nullptr;
}

int BeaconDescriptor::findField(const char *fieldName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    int baseIndex = base ? base->getFieldCount() : 0;
    if (strcmp(fieldName, "claimedPos") == 0) return baseIndex + 0;
    if (strcmp(fieldName, "claimedSpeed") == 0) return baseIndex + 1;
    if (strcmp(fieldName, "genTime") == 0) return baseIndex + 2;
    if (strcmp(fieldName, "linkId") == 0) return baseIndex + 3;
    if (strcmp(fieldName, "epoch") == 0) return baseIndex + 4;
    if (strcmp(fieldName, "digest") == 0) return baseIndex + 5;
    if (strcmp(fieldName, "certAttached") == 0) return baseIndex + 6;
    if (strcmp(fieldName, "gtVehicle") == 0) return baseIndex + 7;
    if (strcmp(fieldName, "gtAttack") == 0) return baseIndex + 8;
    if (strcmp(fieldName, "gtFalse") == 0) return baseIndex + 9;
    if (strcmp(fieldName, "gtGhost") == 0) return baseIndex + 10;
    return base ? base->findField(fieldName) : -1;
}

const char *BeaconDescriptor::getFieldTypeString(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeString(field);
        field -= base->getFieldCount();
    }
    static const char *fieldTypeStrings[] = {
        "veins::Coord",    // FIELD_claimedPos
        "veins::Coord",    // FIELD_claimedSpeed
        "omnetpp::simtime_t",    // FIELD_genTime
        "uint64_t",    // FIELD_linkId
        "int",    // FIELD_epoch
        "uint64_t",    // FIELD_digest
        "bool",    // FIELD_certAttached
        "int",    // FIELD_gtVehicle
        "int",    // FIELD_gtAttack
        "bool",    // FIELD_gtFalse
        "bool",    // FIELD_gtGhost
    };
    return (field >= 0 && field < 11) ? fieldTypeStrings[field] : nullptr;
}

const char **BeaconDescriptor::getFieldPropertyNames(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldPropertyNames(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

const char *BeaconDescriptor::getFieldProperty(int field, const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldProperty(field, propertyName);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

int BeaconDescriptor::getFieldArraySize(omnetpp::any_ptr object, int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldArraySize(object, field);
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        default: return 0;
    }
}

void BeaconDescriptor::setFieldArraySize(omnetpp::any_ptr object, int field, int size) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldArraySize(object, field, size);
            return;
        }
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set array size of field %d of class 'Beacon'", field);
    }
}

const char *BeaconDescriptor::getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldDynamicTypeString(object,field,i);
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        default: return nullptr;
    }
}

std::string BeaconDescriptor::getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValueAsString(object,field,i);
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        case FIELD_claimedPos: return "";
        case FIELD_claimedSpeed: return "";
        case FIELD_genTime: return simtime2string(pp->getGenTime());
        case FIELD_linkId: return uint642string(pp->getLinkId());
        case FIELD_epoch: return long2string(pp->getEpoch());
        case FIELD_digest: return uint642string(pp->getDigest());
        case FIELD_certAttached: return bool2string(pp->getCertAttached());
        case FIELD_gtVehicle: return long2string(pp->getGtVehicle());
        case FIELD_gtAttack: return long2string(pp->getGtAttack());
        case FIELD_gtFalse: return bool2string(pp->getGtFalse());
        case FIELD_gtGhost: return bool2string(pp->getGtGhost());
        default: return "";
    }
}

void BeaconDescriptor::setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValueAsString(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        case FIELD_genTime: pp->setGenTime(string2simtime(value)); break;
        case FIELD_linkId: pp->setLinkId(string2uint64(value)); break;
        case FIELD_epoch: pp->setEpoch(string2long(value)); break;
        case FIELD_digest: pp->setDigest(string2uint64(value)); break;
        case FIELD_certAttached: pp->setCertAttached(string2bool(value)); break;
        case FIELD_gtVehicle: pp->setGtVehicle(string2long(value)); break;
        case FIELD_gtAttack: pp->setGtAttack(string2long(value)); break;
        case FIELD_gtFalse: pp->setGtFalse(string2bool(value)); break;
        case FIELD_gtGhost: pp->setGtGhost(string2bool(value)); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'Beacon'", field);
    }
}

omnetpp::cValue BeaconDescriptor::getFieldValue(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValue(object,field,i);
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        case FIELD_claimedPos: return omnetpp::toAnyPtr(&pp->getClaimedPos()); break;
        case FIELD_claimedSpeed: return omnetpp::toAnyPtr(&pp->getClaimedSpeed()); break;
        case FIELD_genTime: return pp->getGenTime().dbl();
        case FIELD_linkId: return (omnetpp::intval_t)(pp->getLinkId());
        case FIELD_epoch: return pp->getEpoch();
        case FIELD_digest: return (omnetpp::intval_t)(pp->getDigest());
        case FIELD_certAttached: return pp->getCertAttached();
        case FIELD_gtVehicle: return pp->getGtVehicle();
        case FIELD_gtAttack: return pp->getGtAttack();
        case FIELD_gtFalse: return pp->getGtFalse();
        case FIELD_gtGhost: return pp->getGtGhost();
        default: throw omnetpp::cRuntimeError("Cannot return field %d of class 'Beacon' as cValue -- field index out of range?", field);
    }
}

void BeaconDescriptor::setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValue(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        case FIELD_genTime: pp->setGenTime(value.doubleValue()); break;
        case FIELD_linkId: pp->setLinkId(omnetpp::checked_int_cast<uint64_t>(value.intValue())); break;
        case FIELD_epoch: pp->setEpoch(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_digest: pp->setDigest(omnetpp::checked_int_cast<uint64_t>(value.intValue())); break;
        case FIELD_certAttached: pp->setCertAttached(value.boolValue()); break;
        case FIELD_gtVehicle: pp->setGtVehicle(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_gtAttack: pp->setGtAttack(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_gtFalse: pp->setGtFalse(value.boolValue()); break;
        case FIELD_gtGhost: pp->setGtGhost(value.boolValue()); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'Beacon'", field);
    }
}

const char *BeaconDescriptor::getFieldStructName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructName(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    };
}

omnetpp::any_ptr BeaconDescriptor::getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructValuePointer(object, field, i);
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        case FIELD_claimedPos: return omnetpp::toAnyPtr(&pp->getClaimedPos()); break;
        case FIELD_claimedSpeed: return omnetpp::toAnyPtr(&pp->getClaimedSpeed()); break;
        default: return omnetpp::any_ptr(nullptr);
    }
}

void BeaconDescriptor::setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldStructValuePointer(object, field, i, ptr);
            return;
        }
        field -= base->getFieldCount();
    }
    Beacon *pp = omnetpp::fromAnyPtr<Beacon>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'Beacon'", field);
    }
}

Register_Class(Endorsement)

Endorsement::Endorsement(const char *name, short kind) : ::veins::BaseFrame1609_4(name, kind)
{
}

Endorsement::Endorsement(const Endorsement& other) : ::veins::BaseFrame1609_4(other)
{
    copy(other);
}

Endorsement::~Endorsement()
{
    delete [] this->digests;
}

Endorsement& Endorsement::operator=(const Endorsement& other)
{
    if (this == &other) return *this;
    ::veins::BaseFrame1609_4::operator=(other);
    copy(other);
    return *this;
}

void Endorsement::copy(const Endorsement& other)
{
    this->rsuId = other.rsuId;
    this->batchId = other.batchId;
    this->chunkIdx = other.chunkIdx;
    this->nChunks = other.nChunks;
    delete [] this->digests;
    this->digests = (other.digests_arraysize==0) ? nullptr : new uint64_t[other.digests_arraysize];
    digests_arraysize = other.digests_arraysize;
    for (size_t i = 0; i < digests_arraysize; i++) {
        this->digests[i] = other.digests[i];
    }
}

void Endorsement::parsimPack(omnetpp::cCommBuffer *b) const
{
    ::veins::BaseFrame1609_4::parsimPack(b);
    doParsimPacking(b,this->rsuId);
    doParsimPacking(b,this->batchId);
    doParsimPacking(b,this->chunkIdx);
    doParsimPacking(b,this->nChunks);
    b->pack(digests_arraysize);
    doParsimArrayPacking(b,this->digests,digests_arraysize);
}

void Endorsement::parsimUnpack(omnetpp::cCommBuffer *b)
{
    ::veins::BaseFrame1609_4::parsimUnpack(b);
    doParsimUnpacking(b,this->rsuId);
    doParsimUnpacking(b,this->batchId);
    doParsimUnpacking(b,this->chunkIdx);
    doParsimUnpacking(b,this->nChunks);
    delete [] this->digests;
    b->unpack(digests_arraysize);
    if (digests_arraysize == 0) {
        this->digests = nullptr;
    } else {
        this->digests = new uint64_t[digests_arraysize];
        doParsimArrayUnpacking(b,this->digests,digests_arraysize);
    }
}

int Endorsement::getRsuId() const
{
    return this->rsuId;
}

void Endorsement::setRsuId(int rsuId)
{
    this->rsuId = rsuId;
}

int Endorsement::getBatchId() const
{
    return this->batchId;
}

void Endorsement::setBatchId(int batchId)
{
    this->batchId = batchId;
}

int Endorsement::getChunkIdx() const
{
    return this->chunkIdx;
}

void Endorsement::setChunkIdx(int chunkIdx)
{
    this->chunkIdx = chunkIdx;
}

int Endorsement::getNChunks() const
{
    return this->nChunks;
}

void Endorsement::setNChunks(int nChunks)
{
    this->nChunks = nChunks;
}

size_t Endorsement::getDigestsArraySize() const
{
    return digests_arraysize;
}

uint64_t Endorsement::getDigests(size_t k) const
{
    if (k >= digests_arraysize) throw omnetpp::cRuntimeError("Array of size %lu indexed by %lu", (unsigned long)digests_arraysize, (unsigned long)k);
    return this->digests[k];
}

void Endorsement::setDigestsArraySize(size_t newSize)
{
    uint64_t *digests2 = (newSize==0) ? nullptr : new uint64_t[newSize];
    size_t minSize = digests_arraysize < newSize ? digests_arraysize : newSize;
    for (size_t i = 0; i < minSize; i++)
        digests2[i] = this->digests[i];
    for (size_t i = minSize; i < newSize; i++)
        digests2[i] = 0;
    delete [] this->digests;
    this->digests = digests2;
    digests_arraysize = newSize;
}

void Endorsement::setDigests(size_t k, uint64_t digests)
{
    if (k >= digests_arraysize) throw omnetpp::cRuntimeError("Array of size %lu indexed by %lu", (unsigned long)digests_arraysize, (unsigned long)k);
    this->digests[k] = digests;
}

void Endorsement::insertDigests(size_t k, uint64_t digests)
{
    if (k > digests_arraysize) throw omnetpp::cRuntimeError("Array of size %lu indexed by %lu", (unsigned long)digests_arraysize, (unsigned long)k);
    size_t newSize = digests_arraysize + 1;
    uint64_t *digests2 = new uint64_t[newSize];
    size_t i;
    for (i = 0; i < k; i++)
        digests2[i] = this->digests[i];
    digests2[k] = digests;
    for (i = k + 1; i < newSize; i++)
        digests2[i] = this->digests[i-1];
    delete [] this->digests;
    this->digests = digests2;
    digests_arraysize = newSize;
}

void Endorsement::appendDigests(uint64_t digests)
{
    insertDigests(digests_arraysize, digests);
}

void Endorsement::eraseDigests(size_t k)
{
    if (k >= digests_arraysize) throw omnetpp::cRuntimeError("Array of size %lu indexed by %lu", (unsigned long)digests_arraysize, (unsigned long)k);
    size_t newSize = digests_arraysize - 1;
    uint64_t *digests2 = (newSize == 0) ? nullptr : new uint64_t[newSize];
    size_t i;
    for (i = 0; i < k; i++)
        digests2[i] = this->digests[i];
    for (i = k; i < newSize; i++)
        digests2[i] = this->digests[i+1];
    delete [] this->digests;
    this->digests = digests2;
    digests_arraysize = newSize;
}

class EndorsementDescriptor : public omnetpp::cClassDescriptor
{
  private:
    mutable const char **propertyNames;
    enum FieldConstants {
        FIELD_rsuId,
        FIELD_batchId,
        FIELD_chunkIdx,
        FIELD_nChunks,
        FIELD_digests,
    };
  public:
    EndorsementDescriptor();
    virtual ~EndorsementDescriptor();

    virtual bool doesSupport(omnetpp::cObject *obj) const override;
    virtual const char **getPropertyNames() const override;
    virtual const char *getProperty(const char *propertyName) const override;
    virtual int getFieldCount() const override;
    virtual const char *getFieldName(int field) const override;
    virtual int findField(const char *fieldName) const override;
    virtual unsigned int getFieldTypeFlags(int field) const override;
    virtual const char *getFieldTypeString(int field) const override;
    virtual const char **getFieldPropertyNames(int field) const override;
    virtual const char *getFieldProperty(int field, const char *propertyName) const override;
    virtual int getFieldArraySize(omnetpp::any_ptr object, int field) const override;
    virtual void setFieldArraySize(omnetpp::any_ptr object, int field, int size) const override;

    virtual const char *getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const override;
    virtual std::string getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const override;
    virtual omnetpp::cValue getFieldValue(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const override;

    virtual const char *getFieldStructName(int field) const override;
    virtual omnetpp::any_ptr getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const override;
    virtual void setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const override;
};

Register_ClassDescriptor(EndorsementDescriptor)

EndorsementDescriptor::EndorsementDescriptor() : omnetpp::cClassDescriptor(omnetpp::opp_typename(typeid(ppmd::Endorsement)), "veins::BaseFrame1609_4")
{
    propertyNames = nullptr;
}

EndorsementDescriptor::~EndorsementDescriptor()
{
    delete[] propertyNames;
}

bool EndorsementDescriptor::doesSupport(omnetpp::cObject *obj) const
{
    return dynamic_cast<Endorsement *>(obj)!=nullptr;
}

const char **EndorsementDescriptor::getPropertyNames() const
{
    if (!propertyNames) {
        static const char *names[] = {  nullptr };
        omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
        const char **baseNames = base ? base->getPropertyNames() : nullptr;
        propertyNames = mergeLists(baseNames, names);
    }
    return propertyNames;
}

const char *EndorsementDescriptor::getProperty(const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? base->getProperty(propertyName) : nullptr;
}

int EndorsementDescriptor::getFieldCount() const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    return base ? 5+base->getFieldCount() : 5;
}

unsigned int EndorsementDescriptor::getFieldTypeFlags(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeFlags(field);
        field -= base->getFieldCount();
    }
    static unsigned int fieldTypeFlags[] = {
        FD_ISEDITABLE,    // FIELD_rsuId
        FD_ISEDITABLE,    // FIELD_batchId
        FD_ISEDITABLE,    // FIELD_chunkIdx
        FD_ISEDITABLE,    // FIELD_nChunks
        FD_ISARRAY | FD_ISEDITABLE | FD_ISRESIZABLE,    // FIELD_digests
    };
    return (field >= 0 && field < 5) ? fieldTypeFlags[field] : 0;
}

const char *EndorsementDescriptor::getFieldName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldName(field);
        field -= base->getFieldCount();
    }
    static const char *fieldNames[] = {
        "rsuId",
        "batchId",
        "chunkIdx",
        "nChunks",
        "digests",
    };
    return (field >= 0 && field < 5) ? fieldNames[field] : nullptr;
}

int EndorsementDescriptor::findField(const char *fieldName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    int baseIndex = base ? base->getFieldCount() : 0;
    if (strcmp(fieldName, "rsuId") == 0) return baseIndex + 0;
    if (strcmp(fieldName, "batchId") == 0) return baseIndex + 1;
    if (strcmp(fieldName, "chunkIdx") == 0) return baseIndex + 2;
    if (strcmp(fieldName, "nChunks") == 0) return baseIndex + 3;
    if (strcmp(fieldName, "digests") == 0) return baseIndex + 4;
    return base ? base->findField(fieldName) : -1;
}

const char *EndorsementDescriptor::getFieldTypeString(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldTypeString(field);
        field -= base->getFieldCount();
    }
    static const char *fieldTypeStrings[] = {
        "int",    // FIELD_rsuId
        "int",    // FIELD_batchId
        "int",    // FIELD_chunkIdx
        "int",    // FIELD_nChunks
        "uint64_t",    // FIELD_digests
    };
    return (field >= 0 && field < 5) ? fieldTypeStrings[field] : nullptr;
}

const char **EndorsementDescriptor::getFieldPropertyNames(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldPropertyNames(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

const char *EndorsementDescriptor::getFieldProperty(int field, const char *propertyName) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldProperty(field, propertyName);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    }
}

int EndorsementDescriptor::getFieldArraySize(omnetpp::any_ptr object, int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldArraySize(object, field);
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        case FIELD_digests: return pp->getDigestsArraySize();
        default: return 0;
    }
}

void EndorsementDescriptor::setFieldArraySize(omnetpp::any_ptr object, int field, int size) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldArraySize(object, field, size);
            return;
        }
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        case FIELD_digests: pp->setDigestsArraySize(size); break;
        default: throw omnetpp::cRuntimeError("Cannot set array size of field %d of class 'Endorsement'", field);
    }
}

const char *EndorsementDescriptor::getFieldDynamicTypeString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldDynamicTypeString(object,field,i);
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        default: return nullptr;
    }
}

std::string EndorsementDescriptor::getFieldValueAsString(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValueAsString(object,field,i);
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        case FIELD_rsuId: return long2string(pp->getRsuId());
        case FIELD_batchId: return long2string(pp->getBatchId());
        case FIELD_chunkIdx: return long2string(pp->getChunkIdx());
        case FIELD_nChunks: return long2string(pp->getNChunks());
        case FIELD_digests: return uint642string(pp->getDigests(i));
        default: return "";
    }
}

void EndorsementDescriptor::setFieldValueAsString(omnetpp::any_ptr object, int field, int i, const char *value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValueAsString(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        case FIELD_rsuId: pp->setRsuId(string2long(value)); break;
        case FIELD_batchId: pp->setBatchId(string2long(value)); break;
        case FIELD_chunkIdx: pp->setChunkIdx(string2long(value)); break;
        case FIELD_nChunks: pp->setNChunks(string2long(value)); break;
        case FIELD_digests: pp->setDigests(i,string2uint64(value)); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'Endorsement'", field);
    }
}

omnetpp::cValue EndorsementDescriptor::getFieldValue(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldValue(object,field,i);
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        case FIELD_rsuId: return pp->getRsuId();
        case FIELD_batchId: return pp->getBatchId();
        case FIELD_chunkIdx: return pp->getChunkIdx();
        case FIELD_nChunks: return pp->getNChunks();
        case FIELD_digests: return (omnetpp::intval_t)(pp->getDigests(i));
        default: throw omnetpp::cRuntimeError("Cannot return field %d of class 'Endorsement' as cValue -- field index out of range?", field);
    }
}

void EndorsementDescriptor::setFieldValue(omnetpp::any_ptr object, int field, int i, const omnetpp::cValue& value) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldValue(object, field, i, value);
            return;
        }
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        case FIELD_rsuId: pp->setRsuId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_batchId: pp->setBatchId(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_chunkIdx: pp->setChunkIdx(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_nChunks: pp->setNChunks(omnetpp::checked_int_cast<int>(value.intValue())); break;
        case FIELD_digests: pp->setDigests(i,omnetpp::checked_int_cast<uint64_t>(value.intValue())); break;
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'Endorsement'", field);
    }
}

const char *EndorsementDescriptor::getFieldStructName(int field) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructName(field);
        field -= base->getFieldCount();
    }
    switch (field) {
        default: return nullptr;
    };
}

omnetpp::any_ptr EndorsementDescriptor::getFieldStructValuePointer(omnetpp::any_ptr object, int field, int i) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount())
            return base->getFieldStructValuePointer(object, field, i);
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        default: return omnetpp::any_ptr(nullptr);
    }
}

void EndorsementDescriptor::setFieldStructValuePointer(omnetpp::any_ptr object, int field, int i, omnetpp::any_ptr ptr) const
{
    omnetpp::cClassDescriptor *base = getBaseClassDescriptor();
    if (base) {
        if (field < base->getFieldCount()){
            base->setFieldStructValuePointer(object, field, i, ptr);
            return;
        }
        field -= base->getFieldCount();
    }
    Endorsement *pp = omnetpp::fromAnyPtr<Endorsement>(object); (void)pp;
    switch (field) {
        default: throw omnetpp::cRuntimeError("Cannot set field %d of class 'Endorsement'", field);
    }
}

}  // namespace ppmd

namespace omnetpp {

}  // namespace omnetpp

